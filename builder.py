"""
PADRÃO: BUILDER
================
Problema que resolve:
    Um pedido é composto por múltiplos itens com quantidades variáveis, além de
    observações opcionais. Criar o pedido diretamente em uma view com um único
    construtor seria confuso e propenso a erros (objetos parcialmente formados,
    total errado, etc.).

Como está aplicado:
    - PedidoBuilder acumula o estado do pedido em memória (lista interna de itens
      e observações) sem nenhum acesso ao banco de dados.
    - Os métodos add_item(), remove_item() e set_observacoes() retornam self,
      permitindo encadeamento fluente.
    - build() é o único ponto de escrita no banco: persiste Order + OrderItems
      dentro de uma transaction.atomic(), garantindo atomicidade.

Benefício no sistema:
    A view monta o pedido passo a passo e só confirma com build(). Se qualquer
    etapa falhar antes de build(), nada é gravado no banco.
"""

from __future__ import annotations

from decimal import Decimal

from django.db import transaction


class PedidoBuilder:
    """
    Builder para montagem incremental de pedidos.

    Uso típico (fluent interface):
        order = (
            PedidoBuilder()
            .add_item(item_a, 2)
            .add_item(item_b, 1)
            .set_observacoes('Sem cebola')
            .build()
        )
    """

    def __init__(self) -> None:
        # Lista de tuplas (MenuItem, quantidade)
        self._items: list[tuple] = []
        self._observacoes: str = ''

    # ── Métodos de configuração (retornam self para encadeamento) ─────────────

    def add_item(self, menu_item, quantidade: int = 1) -> 'PedidoBuilder':
        """
        Adiciona um item ao pedido.

        Raises:
            ValueError: se quantidade < 1 ou item não estiver disponível.
        """
        if quantidade < 1:
            raise ValueError('A quantidade deve ser pelo menos 1.')
        if not menu_item.disponivel:
            raise ValueError(f'O item "{menu_item.nome}" não está disponível.')

        # Se o item já existe, incrementa a quantidade
        for i, (existing_item, qty) in enumerate(self._items):
            if existing_item.pk == menu_item.pk:
                self._items[i] = (existing_item, qty + quantidade)
                return self

        self._items.append((menu_item, quantidade))
        return self

    def remove_item(self, menu_item) -> 'PedidoBuilder':
        """Remove um item pelo seu pk. Silencioso se não encontrar."""
        self._items = [(item, qty) for item, qty in self._items
                       if item.pk != menu_item.pk]
        return self

    def set_observacoes(self, texto: str) -> 'PedidoBuilder':
        """Define as observações do pedido."""
        self._observacoes = texto.strip() if texto else ''
        return self

    # ── Método de construção final ────────────────────────────────────────────

    @transaction.atomic
    def build(self):
        """
        Persiste o pedido no banco de dados de forma atômica.

        Passos:
        1. Valida que há pelo menos um item.
        2. Cria o objeto Order.
        3. Cria um OrderItem para cada (MenuItem, quantidade).
        4. Calcula e salva o total.
        5. Retorna o Order persistido.

        Raises:
            ValueError: se nenhum item foi adicionado.
        """
        from orders.models import Order, OrderItem  # import local para evitar ciclo

        if not self._items:
            raise ValueError('O pedido deve ter pelo menos um item.')

        order = Order(status='RECEBIDO', observacoes=self._observacoes)
        order.save()

        total = Decimal('0')
        for menu_item, quantidade in self._items:
            preco_unit = menu_item.preco
            subtotal = preco_unit * quantidade
            OrderItem.objects.create(
                order=order,
                menu_item=menu_item,
                quantidade=quantidade,
                preco_unit=preco_unit,
                subtotal=subtotal,
            )
            total += subtotal

        order.total = total
        order.save(update_fields=['total'])

        return order
