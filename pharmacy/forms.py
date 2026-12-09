from django import forms

from .models import Medicine, StockMovement


class BootstrapModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css_class = 'form-select' if isinstance(field.widget, forms.Select) else 'form-control'
            field.widget.attrs['class'] = css_class


class MedicineForm(BootstrapModelForm):
    initial_quantity = forms.IntegerField(
        min_value=0,
        initial=0,
        label='Opening stock',
        help_text='Enter zero if you will record the first delivery separately.',
        widget=forms.NumberInput(attrs={'min': 0}),
    )

    class Meta:
        model = Medicine
        fields = (
            'name',
            'category',
            'buying_price',
            'selling_price',
            'expiry_date',
            'supplier',
        )
        widgets = {
            'expiry_date': forms.DateInput(attrs={'type': 'date'}),
        }


class MedicineUpdateForm(BootstrapModelForm):
    class Meta:
        model = Medicine
        fields = (
            'name',
            'category',
            'buying_price',
            'selling_price',
            'expiry_date',
            'supplier',
        )
        widgets = {
            'expiry_date': forms.DateInput(attrs={'type': 'date'}),
        }


class StockMovementForm(BootstrapModelForm):
    quantity = forms.IntegerField(
        min_value=1,
        widget=forms.NumberInput(attrs={'min': 1}),
    )

    class Meta:
        model = StockMovement
        fields = ('medicine', 'quantity', 'note')
        widgets = {
            'note': forms.Textarea(attrs={'rows': 3}),
        }
