"""Template helpers for search results."""
import re

from django import template
from django.utils.html import escape
from django.utils.safestring import mark_safe

register = template.Library()


def search_terms(query):
    """Distinct search words (2+ characters), longest first so phrases highlight cleanly."""
    words = {}
    for word in (query or "").split():
        if len(word) >= 2:
            words.setdefault(word.lower(), word)
    return sorted(words.values(), key=len, reverse=True)[:8]


@register.filter
def highlight(text, query):
    """
    Escape ``text`` and wrap each search word in <mark>. Matching is done on the
    raw text before escaping, so HTML entities are never split.
    """
    text = "" if text is None else str(text)
    terms = search_terms(query)
    if not terms:
        return escape(text)
    pattern = re.compile("(" + "|".join(re.escape(t) for t in terms) + ")", re.IGNORECASE)
    parts = pattern.split(text)
    out = [f"<mark>{escape(part)}</mark>" if i % 2 else escape(part) for i, part in enumerate(parts)]
    return mark_safe("".join(out))
