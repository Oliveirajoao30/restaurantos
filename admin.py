from django.contrib import admin
from orders.models import MenuItem, Order, OrderItem, Notification


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('preco_unit', 'subtotal')


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ('nome', 'categoria', 'preco', 'disponivel')
    list_filter = ('categoria', 'disponivel')
    search_fields = ('nome',)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('pk', 'status', 'total', 'pago', 'forma_pagamento', 'criado_em')
    list_filter = ('status', 'pago')
    inlines = [OrderItemInline]


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('order', 'tipo', 'status_de', 'status_para', 'criado_em')
    list_filter = ('tipo',)
    readonly_fields = ('order', 'tipo', 'mensagem', 'status_de', 'status_para', 'criado_em')
