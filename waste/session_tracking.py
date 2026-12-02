"""
Login session box ("Your session") shown on the user, staff and admin pages.

It shows who is logged in, since when, how many pages were viewed in this
login session and the pages visited most recently.
The user is logged out automatically after 30 minutes of inactivity
(SESSION_COOKIE_AGE in settings.py).
"""

from datetime import datetime, timezone as dt_timezone
from django.urls import resolve, Resolver404
from django.utils import timezone

# Pages we show in "Recently visited pages" (URL name -> title)
PAGE_TITLES = {
    'home': 'Home',
    'request_pickup': 'Request Pickup',
    'edit_request': 'Edit Request',
    'staff_dashboard': 'My Pickups',
    'admin_dashboard': 'Admin Dashboard',
    'add_staff': 'Add Staff',
    'edit_staff': 'Edit Staff',
    'add_center': 'Add Recycling Center',
}

HOW_MANY_RECENT_PAGES = 5


class SessionTrackingMiddleware:
    """Remembers login time, page count and recent pages inside the session."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):

        if request.user.is_authenticated and request.method == 'GET':
            self.record(request)

        return self.get_response(request)

    def record(self, request):

        session = request.session
        now = timezone.now().timestamp()

        # First page of this login session
        if 'login_at' not in session:
            session['login_at'] = now
            session['page_count'] = 0
            session['recent_pages'] = []

        try:
            match = resolve(request.path_info)
        except Resolver404:
            return

        title = PAGE_TITLES.get(match.url_name)

        if title is None:
            return

        session['page_count'] = session.get('page_count', 0) + 1

        # Newest first, and a page visited again moves to the top
        pages = [p for p in session.get('recent_pages', []) if p['url'] != request.path]
        pages.insert(0, {'title': title, 'url': request.path, 'at': now})
        session['recent_pages'] = pages[:HOW_MANY_RECENT_PAGES]


def _to_local(timestamp):
    moment = datetime.fromtimestamp(timestamp, tz=dt_timezone.utc)
    return timezone.localtime(moment)


def session_info(request):
    """Context processor: gives templates the {{ session_info }} dictionary."""

    user = getattr(request, 'user', None)

    if user is None or not user.is_authenticated or 'login_at' not in request.session:
        return {}

    from django.conf import settings

    return {
        'session_info': {
            'username': user.get_username(),
            'login_at': _to_local(request.session['login_at']),
            'page_count': request.session.get('page_count', 0),
            'timeout_minutes': settings.SESSION_COOKIE_AGE // 60,
            'recent_pages': [
                {'title': p['title'], 'url': p['url'], 'at': _to_local(p['at'])}
                for p in request.session.get('recent_pages', [])
            ],
        }
    }
