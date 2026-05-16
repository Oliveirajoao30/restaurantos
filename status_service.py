from orders.models import Order, Notification
from orders.patterns.observer import (
    OrderStatusSubject,
    KitchenNotifier,
    WaiterNotifier,
    OrderLogger,
)

# Instância única do Subject com todos os observadores registrados.
# Criada no nível do módulo para ser compartilhada entre todas as requisições.
_subject = OrderStatusSubject()
_subject.attach(KitchenNotifier())
_subject.attach(WaiterNotifier())
_subject.attach(OrderLogger())


def avancar_status(order_pk: int) -> Order:
    """
    Avança o status do pedido e dispara as notificações via Observer.

    Returns:
        Order atualizado.
    Raises:
        Order.DoesNotExist: se o pedido não for encontrado.
        ValueError: se o pedido já estiver no status final.
    """
    order = Order.objects.get(pk=order_pk)
    return _subject.advance_status(order)


def listar_notificacoes(order_pk: int | None = None):
    """Retorna notificações, filtradas por pedido se informado."""
    qs = Notification.objects.select_related('order').all()
    if order_pk is not None:
        qs = qs.filter(order_id=order_pk)
    return qs
