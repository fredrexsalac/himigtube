"""Template context shared by every HimigTube page (SEO, version, release gating)."""

from datetime import datetime, timedelta, timezone

from django.conf import settings

# The Philippines has no daylight saving time, so a fixed UTC+8 offset is exact
# (and avoids depending on the tzdata package on Windows development machines).
PHT = timezone(timedelta(hours=8), 'Asia/Manila')


def parse_release_datetime(value):
    """Parse an ISO-8601 string. Naive values are interpreted as Asia/Manila time."""
    if isinstance(value, datetime):
        parsed = value
    else:
        try:
            parsed = datetime.fromisoformat(str(value).strip())
        except (TypeError, ValueError):
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=PHT)
    return parsed


def get_new_year_popup_window(now=None):
    """
    Return the greeting popup activation window and whether it is currently live.

    The popup is never live before NEW_YEAR_POPUP_START (the official release)
    and never after NEW_YEAR_POPUP_END. Both bounds are configurable in settings.
    """
    now = now or datetime.now(timezone.utc)
    start = parse_release_datetime(getattr(settings, 'NEW_YEAR_POPUP_START', ''))
    end = parse_release_datetime(getattr(settings, 'NEW_YEAR_POPUP_END', ''))
    is_live = bool(start) and now >= start and (end is None or now <= end)
    return {
        'start': start,
        'end': end,
        'is_live': is_live,
        'start_ms': int(start.timestamp() * 1000) if start else 0,
        'end_ms': int(end.timestamp() * 1000) if end else 0,
        'server_now_ms': int(now.timestamp() * 1000),
        'storage_key': getattr(settings, 'NEW_YEAR_POPUP_STORAGE_KEY', 'himigtube_new_year_greeting_seen'),
    }


def site_context(request):
    site_url = getattr(settings, 'SITE_URL', '').rstrip('/')
    path = getattr(request, 'path', '/') or '/'
    return {
        'SITE_URL': site_url,
        'CANONICAL_URL': f'{site_url}{path}',
        'APP_VERSION': getattr(settings, 'APP_VERSION', ''),
        'APP_EDITION': getattr(settings, 'APP_EDITION', ''),
        'APP_TAGLINE': getattr(settings, 'APP_TAGLINE', ''),
        'NEW_YEAR': get_new_year_popup_window(),
    }
