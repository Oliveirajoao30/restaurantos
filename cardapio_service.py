from decimal import Decimal

from django.core.exceptions import ValidationError

from orders.models import MenuItem
from orders.patterns.factory import MenuItemFactory


def criar_item(categoria: str, nome: str, preco: Decimal) -> MenuItem:
    """Cria um item do cardápio usando a MenuItemFactory."""
    return MenuItemFactory.create(categoria, nome, preco)


def listar_itens(disponivel: bool | None = None):
    """Retorna queryset de itens do cardápio, filtrado por disponibilidade se informado."""
    qs = MenuItem.objects.all()
    if disponivel is not None:
        qs = qs.filter(disponivel=disponivel)
    return qs


def toggle_disponibilidade(pk: int) -> MenuItem:
    """Inverte o campo disponivel de um MenuItem."""
    item = MenuItem.objects.get(pk=pk)
    item.disponivel = not item.disponivel
    item.save(update_fields=['disponivel'])
    return item


def atualizar_item(pk: int, categoria: str, nome: str, preco: Decimal) -> MenuItem:
    """Atualiza um item do cardápio reutilizando a validação do MenuItemFactory."""
    product_class = MenuItemFactory._registry.get(categoria)
    if product_class is None:
        raise ValidationError(f'Categoria desconhecida: {categoria}')

    product = product_class(nome=nome, preco=preco)
    product.validate()  # pode lançar ValidationError com regras da categoria

    item = MenuItem.objects.get(pk=pk)
    item.nome = nome.strip()
    item.categoria = categoria
    item.preco = preco
    item.save(update_fields=['nome', 'categoria', 'preco'])
    return item


def deletar_item(pk: int) -> None:
    """Exclui um item do cardápio. Levanta ValueError se estiver vinculado a pedidos."""
    from django.db.models.deletion import ProtectedError

    item = MenuItem.objects.get(pk=pk)
    try:
        item.delete()
    except ProtectedError:
        raise ValueError(
            f'O item "{item.nome}" não pode ser excluído pois está vinculado a pedidos existentes.'
        )
