"""
PADRÃO: OBSERVER
=================
Problema que resolve:
    Quando o status de um pedido muda (ex: de RECEBIDO para EM_PREPARO), diversas
    partes do sistema precisam ser notificadas: a cozinha, o garçom, e o log de
    auditoria. Sem o Observer, a lógica de notificação ficaria dentro da view de
    avanço de status, criando forte acoplamento.

Como está aplicado:
    - OrderObserver: interface abstrata com o método update().
    - Observadores concretos:
        * KitchenNotifier: notifica a cozinha quando o pedido entra em preparo.
        * WaiterNotifier: notifica o garçom quando o pedido está pronto para entrega.
        * OrderLogger: registra TODAS as transições de status (auditoria completa).
    - OrderStatusSubject: mantém a lista de observadores, dispara notify() ao
      avançar o status, e persiste Notification records no banco de dados.

Benefício no sistema:
    Para adicionar um novo tipo de notificação (ex: enviar SMS), basta criar uma
    nova subclasse de OrderObserver e registrá-la — sem alterar código existente.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


# ── Interface do Observer ─────────────────────────────────────────────────────

class OrderObserver(ABC):
    """Interface que todos os observadores de pedido devem implementar."""

    @abstractmethod
    def update(self, order, old_status: str, new_status: str) -> None:
        """
        Chamado pelo Subject quando o status de um pedido muda.

        Args:
            order: instância do Order atualizado.
            old_status: código do status anterior.
            new_status: código do novo status.
        """
        ...


# ── Observadores concretos ────────────────────────────────────────────────────

class KitchenNotifier(OrderObserver):
    """
    Notifica a cozinha quando um pedido entra em preparo.
    Relevante apenas para a transição: RECEBIDO → EM_PREPARO.
    """

    def update(self, order, old_status: str, new_status: str) -> None:
        if new_status == 'EM_PREPARO':
            from orders.models import Notification
            Notification.objects.create(
                order=order,
                tipo='COZINHA',
                mensagem=f'Pedido #{order.pk} recebido! Iniciar preparo. Total: R$ {order.total}.',
                status_de=old_status,
                status_para=new_status,
            )


class WaiterNotifier(OrderObserver):
    """
    Notifica o garçom quando um pedido está pronto ou foi entregue.
    Relevante para as transições: EM_PREPARO → PRONTO e PRONTO → ENTREGUE.
    """

    def update(self, order, old_status: str, new_status: str) -> None:
        if new_status == 'PRONTO':
            mensagem = f'Pedido #{order.pk} está PRONTO! Favor retirar na cozinha.'
        elif new_status == 'ENTREGUE':
            mensagem = f'Pedido #{order.pk} foi entregue ao cliente.'
        else:
            return

        from orders.models import Notification
        Notification.objects.create(
            order=order,
            tipo='GARCOM',
            mensagem=mensagem,
            status_de=old_status,
            status_para=new_status,
        )


class OrderLogger(OrderObserver):
    """
    Registra TODAS as transições de status para fins de auditoria.
    Não filtra nenhuma transição.
    """

    def update(self, order, old_status: str, new_status: str) -> None:
        from orders.models import Notification
        Notification.objects.create(
            order=order,
            tipo='LOG',
            mensagem=(
                f'[SISTEMA] Pedido #{order.pk}: status alterado de '
                f'"{old_status}" para "{new_status}".'
            ),
            status_de=old_status,
            status_para=new_status,
        )


# ── Subject ───────────────────────────────────────────────────────────────────

class OrderStatusSubject:
    """
    Sujeito (Subject) que gerencia os observadores e coordena as mudanças
    de status dos pedidos.

    Mantém a máquina de estados linear:
        RECEBIDO → EM_PREPARO → PRONTO → ENTREGUE
    """

    def __init__(self) -> None:
        self._observers: list[OrderObserver] = []

    def attach(self, observer: OrderObserver) -> None:
        """Registra um observador na lista de notificação."""
        if observer not in self._observers:
            self._observers.append(observer)

    def detach(self, observer: OrderObserver) -> None:
        """Remove um observador da lista de notificação."""
        self._observers.remove(observer)

    def notify(self, order, old_status: str, new_status: str) -> None:
        """Notifica todos os observadores registrados sobre a mudança de status."""
        for observer in self._observers:
            observer.update(order, old_status, new_status)

    def advance_status(self, order):
        """
        Avança o pedido para o próximo status na sequência definida e notifica
        todos os observadores.

        Raises:
            ValueError: se o pedido já estiver no status final (ENTREGUE).
        """
        proximo = order.proximo_status()
        if proximo is None:
            raise ValueError(f'O pedido #{order.pk} já está no status final (ENTREGUE).')

        old_status = order.status
        order.status = proximo
        order.save(update_fields=['status', 'atualizado_em'])

        self.notify(order, old_status, proximo)
        return order
