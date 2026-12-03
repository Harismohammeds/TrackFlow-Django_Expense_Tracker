from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone


class Category(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField(max_length=40)
    icon = models.CharField(max_length=8, default='🏷️')
    color = models.CharField(max_length=7, default='#0F6E7C')
    budget = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ['name']
        unique_together = ('user', 'name')

    def __str__(self):
        return self.name


class Expense(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    category = models.ForeignKey(Category, on_delete=models.PROTECT)
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0.01)])
    date = models.DateField(default=timezone.localdate)
    note = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-id']

    def __str__(self):
        return f'{self.category} {self.amount}'


class Income(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0.01)])
    date = models.DateField(default=timezone.localdate)
    source = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering = ['-date', '-id']


class Setting(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    monthly_budget = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)


DEFAULTS = [('Food', '🍜', '#E8833A'), ('Travel', '🚌', '#0F6E7C'), ('Rent', '🏠', '#5B6CCB'),
            ('Bills', '💡', '#D9A21B'), ('Shopping', '🛍️', '#C2477A'), ('Health', '💊', '#3E9B63'),
            ('Other', '✨', '#7A8A90')]


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def seed_categories(sender, instance, created, **kwargs):
    if created:
        Category.objects.bulk_create([Category(user=instance, name=n, icon=i, color=c) for n, i, c in DEFAULTS])


