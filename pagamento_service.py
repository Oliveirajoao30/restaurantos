from decimal import Decimal

from orders.models import Order
from orders.patterns.strategy import (
    DinheiroPayment,
    CartaoCreditoPayment,
    PixPayment,
    PaymentContext,
)


def build_strategy(forma: str, **kwargs):
    """
    Instancia a PaymentStrategy correta com base no código da forma de pagamento.

    Args:
        forma: 'DINHEIRO', 'CARTAO' ou 'PIX'.
        **kwargs: parâmetros específicos de cada estratégia.
    """
    if forma == 'DINHEIRO':
        valor_recebido = Decimal(str(kwargs.get('valor_recebido', '0')))
        return DinheiroPayment(valor_recebido)
    if forma == 'CARTAO':
        parcelas = int(kwargs.get('parcelas', 1))
        return CartaoCreditoPayment(parcelas)
    if forma == 'PIX':
        return PixPayment()
    raise ValueError(f'Forma de pagamento desconhecida: {forma}')


def processar_pagamento(order_pk: int, forma: str, **kwargs) -> dict:
    """
    Busca o pedido, aplica a gorjeta (opcional) e executa o pagamento via Strategy.

    O cliente tem o direito legal de recusar os 10% de serviço; por isso
    incluir_gorjeta é opcional (padrão: True caso não informado).

    Returns:
        Dicionário de recibo retornado pela estratégia, com breakdown de gorjeta.
    """
    order = Order.objects.get(pk=order_pk)

    if order.pago:
        return {
            'metodo': order.get_forma_pagamento_display(),
            'valor': order.total,
            'status': 'aprovado',
            'mensagem': 'Este pedido já foi pago anteriormente.',
        }

    incluir_gorjeta = kwargs.pop('incluir_gorjeta', True)
    gorjeta_valor = Decimal('0')
    valor_total = order.total

    if incluir_gorjeta:
        gorjeta_valor = (order.total * Decimal('0.10')).quantize(Decimal('0.01'))
        valor_total = order.total + gorjeta_valor

    strategy = build_strategy(forma, **kwargs)
    context = PaymentContext(strategy)
    receipt = context.execute(order, valor_total)

    # Adiciona breakdown de gorjeta ao recibo
    receipt['subtotal'] = order.total
    receipt['gorjeta'] = gorjeta_valor
    receipt['incluiu_gorjeta'] = incluir_gorjeta

    return receipt
