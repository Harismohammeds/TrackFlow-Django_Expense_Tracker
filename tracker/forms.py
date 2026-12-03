from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import Category, Expense, Income


class RegisterForm(UserCreationForm):
    pass


class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ['amount', 'category', 'date', 'note']
        widgets = {
            'amount': forms.NumberInput(attrs={'step': '0.01', 'placeholder': '0', 'inputmode': 'decimal', 'autofocus': True}),
            'date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'note': forms.TextInput(attrs={'placeholder': 'What was it for? (optional)'}),
        }

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = Category.objects.filter(user=user)
        self.fields['category'].error_messages['required'] = 'Pick a category.'


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['icon', 'name', 'color']
        widgets = {'icon': forms.TextInput(attrs={'maxlength': 8, 'placeholder': '🏷️'}),
                   'name': forms.TextInput(attrs={'placeholder': 'e.g. Gym'}),
                   'color': forms.TextInput(attrs={'type': 'color'})}


class IncomeForm(forms.ModelForm):
    class Meta:
        model = Income
        fields = ['amount', 'date', 'source']
        widgets = {'amount': forms.NumberInput(attrs={'step': '0.01', 'placeholder': '0', 'inputmode': 'decimal'}),
                   'date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
                   'source': forms.TextInput(attrs={'placeholder': 'Salary, freelance, gift...'})}


