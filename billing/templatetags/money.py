from decimal import Decimal

from django import template

from billing import company

register = template.Library()


@register.filter
def kina(value):
    """1234.5 -> 'K 1,234.50'"""
    if value in (None, ""):
        return ""
    return f"{company.CURRENCY_SYMBOL} {Decimal(value):,.2f}"


@register.filter
def qty(value):
    """Drop trailing zeros: 2.00 -> 2, 1.50 -> 1.5"""
    if value in (None, ""):
        return ""
    d = Decimal(value).normalize()
    return f"{d:f}"
