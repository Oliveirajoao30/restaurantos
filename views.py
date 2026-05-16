from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render

from orders.forms import MenuItemForm, PagamentoForm, PedidoForm
from orders.models import MenuItem, Order
from orders.services import (
    cardapio_service,
    pagamento_service,
    pedido_service,
    status_service,
)


# ── Painel principal ──────────────────────────────────────────────────────────

def painel(request):
    """Dashboard: 4 colunas Kanban. A coluna Entregue agrega pagos e não pagos."""
    orders_recebido   = Order.objects.filter(status='RECEBIDO').prefetch_related('items')
    orders_em_preparo = Order.objects.filter(status='EM_PREPARO').prefetch_related('items')
    orders_pronto     = Order.objects.filter(status='PRONTO').prefetch_related('items')
    orders_entregue   = Order.objects.filter(status='ENTREGUE').prefetch_related('items').order_by('pago', '-criado_em')

    return render(request, 'orders/painel.html', {
        'orders_recebido':   orders_recebido,
        'orders_em_preparo': orders_em_preparo,
        'orders_pronto':     orders_pronto,
        'orders_entregue':   orders_entregue,
        'n_aguardando': orders_entregue.filter(pago=False).count(),
    })


# ── Cardápio ──────────────────────────────────────────────────────────────────

def cardapio_list(request):
    """Lista todos os itens do cardápio."""
    categoria_filtro = request.GET.get('categoria', '')
    itens = cardapio_service.listar_itens()
    if categoria_filtro:
        itens = itens.filter(categoria=categoria_filtro)
    return render(request, 'orders/cardapio_list.html', {
        'itens': itens,
        'categorias': MenuItem.CATEGORIA_CHOICES,
        'categoria_ativa': categoria_filtro,
    })


def cardapio_create(request):
    """Cria um novo item do cardápio via MenuItemFactory (Factory Pattern)."""
    if request.method == 'POST':
        form = MenuItemForm(request.POST)
        if form.is_valid():
            try:
                cardapio_service.criar_item(
                    categoria=form.cleaned_data['categoria'],
                    nome=form.cleaned_data['nome'],
                    preco=form.cleaned_data['preco'],
                )
                messages.success(request, 'Item adicionado ao cardápio com sucesso!')
                return redirect('cardapio_list')
            except ValidationError as e:
                form.add_error(None, e)
    else:
        form = MenuItemForm()
    return render(request, 'orders/cardapio_create.html', {'form': form})


def cardapio_toggle(request, pk):
    """Ativa/desativa um item do cardápio."""
    if request.method == 'POST':
        item = cardapio_service.toggle_disponibilidade(pk)
        estado = 'ativado' if item.disponivel else 'desativado'
        messages.info(request, f'Item "{item.nome}" foi {estado}.')
    return redirect('cardapio_list')


def cardapio_edit(request, pk):
    """Edita um item do cardápio, reutilizando a validação do MenuItemFactory."""
    item = get_object_or_404(MenuItem, pk=pk)
    if request.method == 'POST':
        form = MenuItemForm(request.POST)
        if form.is_valid():
            try:
                cardapio_service.atualizar_item(
                    pk=pk,
                    categoria=form.cleaned_data['categoria'],
                    nome=form.cleaned_data['nome'],
                    preco=form.cleaned_data['preco'],
                )
                messages.success(request, f'Item "{form.cleaned_data["nome"]}" atualizado com sucesso!')
                return redirect('cardapio_list')
            except ValidationError as e:
                form.add_error(None, e)
    else:
        form = MenuItemForm(initial={
            'categoria': item.categoria,
            'nome': item.nome,
            'preco': item.preco,
        })
    return render(request, 'orders/cardapio_edit.html', {'form': form, 'item': item})


def cardapio_delete(request, pk):
    """Exclui um item do cardápio, com confirmação e tratamento de itens em uso."""
    item = get_object_or_404(MenuItem, pk=pk)
    if request.method == 'POST':
        try:
            cardapio_service.deletar_item(pk)
            messages.success(request, f'Item "{item.nome}" excluído com sucesso.')
        except ValueError as e:
            messages.error(request, str(e))
        return redirect('cardapio_list')
    return render(request, 'orders/cardapio_delete.html', {'item': item})


# ── Pedidos ───────────────────────────────────────────────────────────────────

def pedido_novo(request):
    """Monta um pedido usando o PedidoBuilder (Builder Pattern)."""
    itens_disponiveis = cardapio_service.listar_itens(disponivel=True)

    if request.method == 'POST':
        form = PedidoForm(request.POST)
        if form.is_valid():
            # Coleta os itens selecionados no formulário dinâmico
            items_com_qtd = []
            for item in itens_disponiveis:
                qty_str = request.POST.get(f'qty_{item.pk}', '0').strip()
                try:
                    qty = int(qty_str)
                except ValueError:
                    qty = 0
                if qty > 0:
                    items_com_qtd.append((item.pk, qty))

            if not items_com_qtd:
                messages.error(request, 'Adicione pelo menos um item ao pedido.')
            else:
                try:
                    order = pedido_service.criar_pedido(
                        items_com_qtd=items_com_qtd,
                        observacoes=form.cleaned_data.get('observacoes', ''),
                    )
                    messages.success(request, f'Pedido #{order.pk} criado com sucesso!')
                    return redirect('pedido_detalhe', pk=order.pk)
                except (ValueError, Exception) as e:
                    messages.error(request, str(e))
    else:
        form = PedidoForm()

    return render(request, 'orders/pedido_novo.html', {
        'form': form,
        'itens_disponiveis': itens_disponiveis,
        'categorias': MenuItem.CATEGORIA_CHOICES,
    })


def pedido_detalhe(request, pk):
    """Detalhe de um pedido com histórico de notificações."""
    order = get_object_or_404(Order, pk=pk)
    notificacoes = status_service.listar_notificacoes(order_pk=pk)
    return render(request, 'orders/pedido_detalhe.html', {
        'order': order,
        'notificacoes': notificacoes,
    })


def pedido_avancar_status(request, pk):
    """Avança o status do pedido — dispara o Observer Pattern."""
    if request.method == 'POST':
        try:
            order = status_service.avancar_status(pk)
            messages.success(
                request,
                f'Pedido #{order.pk} atualizado para: {order.get_status_display()}',
            )
        except ValueError as e:
            messages.warning(request, str(e))
    return redirect('painel')


def pedido_fechar(request, pk):
    """Seleciona a forma de pagamento e executa o Strategy Pattern."""
    order = get_object_or_404(Order, pk=pk)
    receipt = None

    if request.method == 'POST':
        form = PagamentoForm(request.POST)
        if form.is_valid():
            forma = form.cleaned_data['forma']
            incluir_gorjeta = form.cleaned_data['incluir_gorjeta']
            kwargs = {'incluir_gorjeta': incluir_gorjeta}
            if forma == 'DINHEIRO':
                kwargs['valor_recebido'] = form.cleaned_data['valor_recebido']
            elif forma == 'CARTAO':
                kwargs['parcelas'] = form.cleaned_data['parcelas']

            receipt = pagamento_service.processar_pagamento(
                order_pk=pk, forma=forma, **kwargs
            )
            if receipt['status'] == 'aprovado':
                order.refresh_from_db()
                messages.success(request, receipt['mensagem'])
    else:
        form = PagamentoForm()

    return render(request, 'orders/pedido_fechar.html', {
        'order': order,
        'form': form,
        'receipt': receipt,
    })


# ── Notificações ──────────────────────────────────────────────────────────────

def notificacoes_list(request):
    """Log de todas as notificações geradas pelo sistema."""
    notificacoes = status_service.listar_notificacoes()
    return render(request, 'orders/notificacoes_list.html', {
        'notificacoes': notificacoes,
    })
