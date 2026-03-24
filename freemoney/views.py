from decimal import Decimal, InvalidOperation

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.db import IntegrityError
from django.shortcuts import redirect, render

from .models import BankAccount, Transfer


def _build_account_number(user_id):
	return f'4582{user_id:08d}'


def _get_or_create_account(user):
	account, created = BankAccount.objects.get_or_create(
		user=user,
		defaults={
			'account_number': _build_account_number(user.id),
		},
	)
	if created and not account.account_number:
		account.account_number = _build_account_number(user.id)
		account.save(update_fields=['account_number'])
	return account


def home(request):
	context = {
		'message': '',
		'message_type': ''
	}

	if request.method == 'POST':
		action = request.POST.get('action')

		if action == 'login':
			username = request.POST.get('username', '').strip()
			password = request.POST.get('password', '')

			user = authenticate(request, username=username, password=password)
			if user is None:
				context['message'] = 'Invalid username or password.'
				context['message_type'] = 'error'
			else:
				login(request, user)
				return redirect('home')

		elif action == 'logout':
			logout(request)
			return redirect('home')

		elif action == 'transfer' and request.user.is_authenticated:
			account = _get_or_create_account(request.user)
			recipient_name = request.POST.get('recipient_name', '').strip()
			recipient_account = request.POST.get('recipient_account', '').strip()
			amount_raw = request.POST.get('amount', '').strip()
			note = request.POST.get('note', '').strip()

			if not recipient_name or not recipient_account or not amount_raw:
				context['message'] = 'Please complete all required transfer fields.'
				context['message_type'] = 'error'
			else:
				try:
					amount = Decimal(amount_raw)
				except (InvalidOperation, ValueError):
					amount = Decimal('0')

				if amount <= 0:
					context['message'] = 'Transfer amount must be greater than zero.'
					context['message_type'] = 'error'
				elif amount > account.balance:
					context['message'] = 'Insufficient balance for this transfer.'
					context['message_type'] = 'error'
				else:
					account.balance -= amount
					account.save(update_fields=['balance'])
					Transfer.objects.create(
						account=account,
						recipient_name=recipient_name,
						recipient_account=recipient_account,
						amount=amount,
						note=note,
					)
					context['message'] = f'₹ {amount:,.2f} transferred successfully to {recipient_name}.'
					context['message_type'] = 'success'

	context['is_authenticated'] = request.user.is_authenticated
	context['username'] = request.user.username if request.user.is_authenticated else ''

	if request.user.is_authenticated:
		account = _get_or_create_account(request.user)
		masked_account = account.account_number[-4:]
		recent_transfers = account.transfers.all()[:5]

		context['account'] = account
		context['available_balance'] = account.balance
		context['total_deposits'] = account.total_deposits
		context['masked_account'] = f'**** {masked_account}'
		context['recent_transfers'] = recent_transfers
		context['last_login_text'] = 'Today'

	return render(request, 'home.html', context)


def signup(request):
	context = {
		'message': '',
		'message_type': ''
	}

	if request.method == 'POST':
		username = request.POST.get('username', '').strip()
		email = request.POST.get('email', '').strip()
		password = request.POST.get('password', '')
		confirm_password = request.POST.get('confirm_password', '')

		if not username or not email or not password:
			context['message'] = 'Please fill all sign up fields.'
			context['message_type'] = 'error'
		elif password != confirm_password:
			context['message'] = 'Passwords do not match.'
			context['message_type'] = 'error'
		elif len(password) < 6:
			context['message'] = 'Password must be at least 6 characters.'
			context['message_type'] = 'error'
		else:
			try:
				user = User.objects.create_user(username=username, email=email, password=password)
				BankAccount.objects.create(
					user=user,
					account_number=_build_account_number(user.id),
				)
				return redirect('home')
			except IntegrityError:
				context['message'] = 'Username already exists.'
				context['message_type'] = 'error'

	return render(request, 'signup.html', context)
