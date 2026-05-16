from decimal import Decimal

from django import forms

from orders.models import MenuItem


class MenuItemForm(forms.Form):
    nome = forms.CharField(
        max_length=120,
        label='Nome',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Frango Grelhado'}),
    )
    categoria = forms.ChoiceField(
        choices=MenuItem.CATEGORIA_CHOICES,
        label='Categoria',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    preco = forms.DecimalField(
        max_digits=8,
        decimal_places=2,
        min_value=0.01,
        label='Preço (R$)',
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
    )

    def clean(self):
        cleaned = super().clean()
        categoria = cleaned.get('categoria')
        preco = cleaned.get('preco')

        if categoria == 'PRATO_PRINCIPAL' and preco is not None:
            if preco < Decimal('10.00'):
                self.add_error('preco', 'Pratos principais devem custar no mínimo R$ 10,00.')

        if categoria == 'BEBIDA' and preco is not None:
            if preco > Decimal('100.00'):
                self.add_error('preco', 'Bebidas não podem custar mais de R$ 100,00.')

        return cleaned


class PedidoForm(forms.Form):
    observacoes = forms.CharField(
        required=False,
        label='Observações',
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Ex: Sem cebola, bem passado...',
        }),
    )


class PagamentoForm(forms.Form):
    FORMA_CHOICES = [
        ('DINHEIRO', 'Dinheiro'),
        ('CARTAO', 'Cartão de Crédito'),
        ('PIX', 'PIX'),
    ]
    PARCELAS_CHOICES = [(i, f'{i}x') for i in range(1, 13)]

    forma = forms.ChoiceField(
        choices=FORMA_CHOICES,
        label='Forma de Pagamento',
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        initial='PIX',
    )
    valor_recebido = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=False,
        label='Valor Recebido (R$)',
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
    )
    parcelas = forms.ChoiceField(
        choices=PARCELAS_CHOICES,
        required=False,
        label='Número de Parcelas',
        widget=forms.Select(attrs={'class': 'form-select'}),
        initial=1,
    )

    incluir_gorjeta = forms.BooleanField(
        required=False,
        initial=True,
        label='Incluir 10% de serviço (garçom)',
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
    )

    def clean(self):
        cleaned = super().clean()
        forma = cleaned.get('forma')
        if forma == 'DINHEIRO' and not cleaned.get('valor_recebido'):
            self.add_error('valor_recebido', 'Informe o valor recebido para pagamento em dinheiro.')
        return cleaned
