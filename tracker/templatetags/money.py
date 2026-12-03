import re
from django import template
register = template.Library()


@register.filter
def money(value):
    """Format as rupees with Indian digit grouping: 1234567.5 -> ₹12,34,567.50"""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return '₹0'
    whole, _, dec = f'{abs(v):.2f}'.partition('.')
    head, tail = whole[:-3], whole[-3:]
    whole = (re.sub(r'(\d)(?=(\d\d)+$)', r'\1,', head) + ',' + tail) if head else tail
    return ('-' if v < 0 else '') + '₹' + whole + ('' if dec == '00' else '.' + dec)
