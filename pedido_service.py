from orders.models import MenuItem, Order
from orders.patterns.builder import PedidoBuilder


def criar_pedido(items_com_qtd: list[tuple[int, int]], observacoes: str = '') -> Order:
    """
    Cria um pedido completo usando o PedidoBuilder.

    Args:
        items_com_qtd: lista de (menu_item_pk, quantidade).
        observacoes: texto livre de observações.

    Returns:
        Order persistido no banco de dados.
    """
    builder = PedidoBuilder()

    for item_pk, quantidade in items_com_qtd:
        menu_item = MenuItem.objects.get(pk=item_pk)
        builder.add_item(menu_item, quantidade)

    builder.set_observacoes(observacoes)
    return builder.build()
