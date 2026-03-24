from decimal import Decimal

from django.contrib.auth.models import User
from django.db import models


class BankAccount(models.Model):
	user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='bank_account')
	account_number = models.CharField(max_length=16, unique=True)
	ifsc_code = models.CharField(max_length=11, default='TWBK000031')
	balance = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('124500.00'))
	total_deposits = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('875000.00'))

	def __str__(self):
		return f'{self.user.username} - {self.account_number}'


class Transfer(models.Model):
	account = models.ForeignKey(BankAccount, on_delete=models.CASCADE, related_name='transfers')
	recipient_name = models.CharField(max_length=120)
	recipient_account = models.CharField(max_length=24)
	amount = models.DecimalField(max_digits=12, decimal_places=2)
	note = models.CharField(max_length=200, blank=True)
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		ordering = ['-created_at']

	def __str__(self):
		return f'Transfer {self.amount} to {self.recipient_name}'
