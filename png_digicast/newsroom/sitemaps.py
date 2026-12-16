from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import Article, Category


class ArticleSitemap(Sitemap):
    changefreq = "daily"
    priority = 0.8

    def items(self):
        return Article.objects.published().order_by("-published_at")

    def lastmod(self, obj):
        return obj.updated_at


class CategorySitemap(Sitemap):
    changefreq = "hourly"
    priority = 0.6

    def items(self):
        return Category.objects.all()


class StaticViewSitemap(Sitemap):
    changefreq = "weekly"

    def items(self):
        return [
            "newsroom:home",
            "newsroom:live_hub",
            "newsroom:videos",
            "newsroom:regional",
            "newsroom:services",
            "newsroom:advertise",
            "newsroom:contact",
            "newsroom:about",
        ]

    def location(self, item):
        return reverse(item)

    def priority(self, item):
        return 1.0 if item == "newsroom:home" else 0.5


sitemaps = {
    "static": StaticViewSitemap,
    "categories": CategorySitemap,
    "articles": ArticleSitemap,
}
