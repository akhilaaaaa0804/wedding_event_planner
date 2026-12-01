from django import forms
from .models import Guest

class GuestForm(forms.ModelForm):
    class Meta:
        model = Guest
        fields = ['name', 'status', 'table_number', 'dietary_preference']
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'Guest Name', 'required': True}),
            'status': forms.Select(),
            'table_number': forms.TextInput(attrs={'placeholder': 'e.g. Table 4'}),
            'dietary_preference': forms.Select(),
        }