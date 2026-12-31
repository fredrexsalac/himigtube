from datetime import datetime, timezone

from django.contrib.sitemaps import Sitemap
from django.urls import reverse


class StaticViewSitemap(Sitemap):
    """Public, indexable pages only. Dynamic result pages are intentionally excluded."""

    changefreq = "weekly"
    priority = 1.0
    protocol = "https"

    def items(self):
        return ['converter:home']

    def location(self, item):
        return reverse(item)

    def lastmod(self, item):
        return datetime(2027, 1, 1, tzinfo=timezone.utc)
