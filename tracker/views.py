import csv
from calendar import month_abbr, monthrange
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, ProtectedError, Q, Sum
from django.db.models.functions import TruncMonth
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from .forms import CategoryForm, ExpenseForm, IncomeForm, RegisterForm
from .models import Category, Expense, Income, Setting


def register(request):
    form = RegisterForm(request.POST or None)
    if form.is_valid():
        login(request, form.save())
        messages.success(request, 'Welcome to TrackFlow. Your categories are ready.')
        return redirect('dashboard')
    return render(request, 'registration/register.html', {'form': form})


RANGES = ['day', 'week', 'month', 'year']
PREV = {'day': 'yesterday', 'week': 'the same point last week',
        'month': 'the same point last month', 'year': 'the same point last year'}


def _period(rng, today):
    if rng == 'day':
        return today, today - timedelta(days=1), today - timedelta(days=1)
    if rng == 'week':
        s = today - timedelta(days=today.weekday())
        return s, s - timedelta(days=7), today - timedelta(days=7)
    if rng == 'year':
        y = today.year - 1
        return today.replace(month=1, day=1), date(y, 1, 1), date(y, today.month, min(today.day, monthrange(y, today.month)[1]))
    s = today.replace(day=1)
    last = s - timedelta(days=1)
    ps = last.replace(day=1)
    return s, ps, ps.replace(day=min(today.day, last.day))


def _state(p):
    return 'over' if p >= 100 else 'warn' if p >= 80 else 'ok'


@login_required
def dashboard(request):
    today = timezone.localdate()
    rng = request.GET.get('range')
    if rng not in ('day', 'week', 'month', 'year'):
        rng = 'month'
    start = {'day': today, 'week': today - timedelta(days=6), 'month': today.replace(day=1),
             'year': today.replace(month=1, day=1)}[rng]
    label = {'day': 'spent today', 'week': 'spent in the last 7 days',
             'month': f"spent so far in {today.strftime('%B')}", 'year': f'spent so far in {today.year}'}[rng]
    qs = Expense.objects.filter(user=request.user)
    period = qs.filter(date__gte=start, date__lte=today)
    agg = period.aggregate(t=Sum('amount'), n=Count('id'))
    total = agg['t'] or Decimal(0)
    income = Income.objects.filter(user=request.user, date__gte=start, date__lte=today
                                   ).aggregate(t=Sum('amount'))['t'] or Decimal(0)
    note, budget, pct = '', None, None
    if rng == 'month':
        pe = start - timedelta(days=1)
        ps = pe.replace(day=1)
        prev = qs.filter(date__gte=ps, date__lte=ps.replace(day=min(today.day, pe.day))
                         ).aggregate(t=Sum('amount'))['t'] or Decimal(0)
        if prev:
            p = round(abs(total - prev) / prev * 100)
            note = f"That is {p}% {'more' if total > prev else 'less'} than the same point last month."
        budget = Setting.objects.filter(user=request.user).values_list('monthly_budget', flat=True).first()
        if budget:
            pct = round(total / budget * 100)

    by_cat = list(period.values('category__name', 'category__color', 'category__icon')
                  .annotate(t=Sum('amount')).order_by('-t'))
    ring = {'labels': [c['category__name'] for c in by_cat], 'data': [float(c['t']) for c in by_cat],
            'colors': [c['category__color'] for c in by_cat]}

    months, y, m = [], today.year, today.month
    for _ in range(6):
        months.append((y, m))
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
    months.reverse()
    sums = {(r['m'].year, r['m'].month): r['t'] for r in
            qs.filter(date__gte=date(*months[0], 1)).annotate(m=TruncMonth('date'))
            .values('m').annotate(t=Sum('amount')).order_by('m')}
    trend = {'labels': [month_abbr[mm] for _, mm in months], 'data': [float(sums.get(k, 0)) for k in months]}

    return render(request, 'tracker/dashboard.html', {
        'total': total, 'count': agg['n'], 'label': label, 'note': note, 'rng': rng,
        'ranges': [('day', 'Day'), ('week', 'Week'), ('month', 'Month'), ('year', 'Year')],
        'avg': total / ((today - start).days + 1), 'income': income, 'saved': income - total,
        'budget': budget, 'pct': pct, 'bar': min(pct, 100) if pct is not None else 0,
        'biggest': period.select_related('category').order_by('-amount').first(),
        'by_cat': by_cat[:5], 'recent': qs.select_related('category')[:6], 'ring': ring, 'trend': trend})


def _d(value):
    try:
        return parse_date(value or '')
    except ValueError:
        return None


def _filtered(request):
    qs = Expense.objects.filter(user=request.user).select_related('category')
    q, cat = request.GET.get('q', '').strip(), request.GET.get('category', '')
    d1, d2 = _d(request.GET.get('from')), _d(request.GET.get('to'))
    if q:
        qs = qs.filter(Q(note__icontains=q) | Q(category__name__icontains=q))
    if cat.isdigit():
        qs = qs.filter(category_id=cat)
    if d1:
        qs = qs.filter(date__gte=d1)
    if d2:
        qs = qs.filter(date__lte=d2)
    return qs


@login_required
def expense_list(request):
    qs = _filtered(request)
    page = Paginator(qs, 15).get_page(request.GET.get('page'))
    params = request.GET.copy()
    params.pop('page', None)
    return render(request, 'tracker/expense_list.html', {
        'page': page, 'total': qs.aggregate(t=Sum('amount'))['t'] or 0, 'count': qs.count(),
        'categories': Category.objects.filter(user=request.user), 'qs': params.urlencode(),
        'filtered': bool(params), 'selected': request.GET.get('category', '')})


@login_required
def expense_save(request, pk=None):
    instance = get_object_or_404(Expense, pk=pk, user=request.user) if pk else None
    form = ExpenseForm(request.POST or None, instance=instance, user=request.user)
    if form.is_valid():
        e = form.save(commit=False)
        e.user = request.user
        e.save()
        messages.success(request, 'Expense saved.' if instance else 'Expense added.')
        return redirect('expenses')
    return render(request, 'tracker/expense_form.html', {
        'form': form, 'editing': instance, 'categories': Category.objects.filter(user=request.user)})


@login_required
def expense_delete(request, pk):
    e = get_object_or_404(Expense, pk=pk, user=request.user)
    if request.method == 'POST':
        e.delete()
        messages.success(request, 'Expense deleted.')
        return redirect('expenses')
    return render(request, 'tracker/expense_delete.html', {'e': e})


@login_required
def export_csv(request):
    resp = HttpResponse(content_type='text/csv')
    resp['Content-Disposition'] = 'attachment; filename="expenses.csv"'
    w = csv.writer(resp)
    w.writerow(['Date', 'Category', 'Amount', 'Note'])
    for e in _filtered(request):
        w.writerow([e.date.isoformat(), e.category.name, e.amount, e.note])
    return resp


def _dec(v):
    try:
        d = Decimal((v or '').strip())
        return d if 0 < d < Decimal('100000000') else None
    except InvalidOperation:
        return None


@login_required
def categories(request):
    setting, _ = Setting.objects.get_or_create(user=request.user)
    form = CategoryForm()
    if request.method == 'POST' and 'save_budgets' in request.POST:
        setting.monthly_budget = _dec(request.POST.get('overall'))
        setting.save()
        for c in Category.objects.filter(user=request.user):
            c.budget = _dec(request.POST.get(f'b{c.id}'))
            c.save(update_fields=['budget'])
        messages.success(request, 'Budgets saved.')
        return redirect('categories')
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            c = form.save(commit=False)
            c.user = request.user
            if Category.objects.filter(user=request.user, name__iexact=c.name).exists():
                form.add_error('name', 'You already have a category with this name.')
            else:
                c.save()
                messages.success(request, f'Added {c.name}.')
                return redirect('categories')
    cats = Category.objects.filter(user=request.user).annotate(n=Count('expense'), spent=Sum('expense__amount'))
    return render(request, 'tracker/categories.html', {'form': form, 'cats': cats, 'setting': setting})


@login_required
def income(request):
    form = IncomeForm(request.POST or None)
    if form.is_valid():
        i = form.save(commit=False)
        i.user = request.user
        i.save()
        messages.success(request, 'Income added.')
        return redirect('income')
    today = timezone.localdate()
    qs = Income.objects.filter(user=request.user)
    return render(request, 'tracker/income.html', {
        'form': form, 'items': qs[:40],
        'month': qs.filter(date__gte=today.replace(day=1)).aggregate(t=Sum('amount'))['t'] or 0,
        'year': qs.filter(date__gte=today.replace(month=1, day=1)).aggregate(t=Sum('amount'))['t'] or 0})


@login_required
@require_POST
def income_delete(request, pk):
    get_object_or_404(Income, pk=pk, user=request.user).delete()
    messages.success(request, 'Income deleted.')
    return redirect('income')


@login_required
@require_POST
def category_delete(request, pk):
    c = get_object_or_404(Category, pk=pk, user=request.user)
    try:
        c.delete()
        messages.success(request, f'Deleted {c.name}.')
    except ProtectedError:
        messages.error(request, f'{c.name} still has expenses. Move or delete them first.')
    return redirect('categories')


