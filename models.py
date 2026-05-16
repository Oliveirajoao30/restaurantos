from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models


class MenuItem(models.Model):
    CATEGORIA_CHOICES = [
        ('ENTRADA', 'Entrada'),
        ('PRATO_PRINCIPAL', 'Prato Principal'),
        ('SOBREMESA', 'Sobremesa'),
        ('BEBIDA', 'Bebida'),
    ]

    nome = models.CharField(max_length=120)
    categoria = models.CharField(max_length=20, choices=CATEGORIA_CHOICES)
    preco = models.DecimalField(max_digits=8, decimal_places=2)
    disponivel = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['categoria', 'nome']
        verbose_name = 'Item do Cardápio'
        verbose_name_plural = 'Itens do Cardápio'

    def __str__(self):
        return f'{self.nome} ({self.get_categoria_display()}) — R$ {self.preco}'

    def clean(self):
        if self.categoria == 'PRATO_PRINCIPAL' and self.preco is not None:
            if self.preco < Decimal('10.00'):
                raise ValidationError(
                    {'preco': 'Pratos principais devem custar no mínimo R$ 10,00.'}
                )
        if self.categoria == 'BEBIDA' and self.preco is not None:
            if self.preco > Decimal('100.00'):
                raise ValidationError(
                    {'preco': 'Bebidas não podem custar mais de R$ 100,00.'}
                )


class Order(models.Model):
    STATUS_CHOICES = [
        ('RECEBIDO', 'Recebido'),
        ('EM_PREPARO', 'Em Preparo'),
        ('PRONTO', 'Pronto'),
        ('ENTREGUE', 'Entregue'),
    ]
    PAYMENT_CHOICES = [
        ('DINHEIRO', 'Dinheiro'),
        ('CARTAO', 'Cartão de Crédito'),
        ('PIX', 'PIX'),
    ]

    STATUS_FLOW = ['RECEBIDO', 'EM_PREPARO', 'PRONTO', 'ENTREGUE']

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='RECEBIDO')
    observacoes = models.TextField(blank=True)
    forma_pagamento = models.CharField(max_length=20, choices=PAYMENT_CHOICES, blank=True)
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    pago = models.BooleanField(default=False)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-criado_em']
        verbose_name = 'Pedido'
        verbose_name_plural = 'Pedidos'

    def __str__(self):
        return f'Pedido #{self.pk} — {self.get_status_display()}'

    def proximo_status(self):
        idx = self.STATUS_FLOW.index(self.status)
        if idx < len(self.STATUS_FLOW) - 1:
            return self.STATUS_FLOW[idx + 1]
        return None


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    menu_item = models.ForeignKey(MenuItem, on_delete=models.PROTECT)
    quantidade = models.PositiveIntegerField(default=1)
    preco_unit = models.DecimalField(max_digits=8, decimal_places=2)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        verbose_name = 'Item do Pedido'
        verbose_name_plural = 'Itens do Pedido'

    def __str__(self):
        return f'{self.quantidade}x {self.menu_item.nome}'


class Notification(models.Model):
    TIPO_CHOICES = [
        ('COZINHA', 'Cozinha'),
        ('GARCOM', 'Garçom'),
        ('LOG', 'Log do Sistema'),
    ]

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='notifications')
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES)
    mensagem = models.TextField()
    status_de = models.CharField(max_length=20)
    status_para = models.CharField(max_length=20)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-criado_em']
        verbose_name = 'Notificação'
        verbose_name_plural = 'Notificações'

    def __str__(self):
        return f'[{self.get_tipo_display()}] Pedido #{self.order_id}: {self.status_de} → {self.status_para}'
