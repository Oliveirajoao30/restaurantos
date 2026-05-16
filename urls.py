from django.urls import path
from orders import views

urlpatterns = [
    path('', views.painel, name='painel'),

    # Cardápio
    path('cardapio/', views.cardapio_list, name='cardapio_list'),
    path('cardapio/novo/', views.cardapio_create, name='cardapio_create'),
    path('cardapio/<int:pk>/toggle/',   views.cardapio_toggle, name='cardapio_toggle'),
    path('cardapio/<int:pk>/editar/',   views.cardapio_edit,   name='cardapio_edit'),
    path('cardapio/<int:pk>/excluir/',  views.cardapio_delete, name='cardapio_delete'),

    # Pedidos
    path('pedidos/novo/', views.pedido_novo, name='pedido_novo'),
    path('pedidos/<int:pk>/', views.pedido_detalhe, name='pedido_detalhe'),
    path('pedidos/<int:pk>/avancar/', views.pedido_avancar_status, name='pedido_avancar'),
    path('pedidos/<int:pk>/fechar/', views.pedido_fechar, name='pedido_fechar'),

    # Notificações
    path('notificacoes/', views.notificacoes_list, name='notificacoes_list'),
]
