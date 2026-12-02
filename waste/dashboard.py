"""
Numbers shown at the top of the Admin Dashboard.
Kept in its own file so views.py stays easy to read.
"""

from django.apps import apps
from django.contrib import admin
from django.contrib.auth.models import User
from django.urls import reverse
from django.db.models import Sum
from django.db.models.functions import Lower
from .models import (
    WasteRequest,
    Staff,
    PickupAssignment,
    RecyclingCenter,
    RecyclingRecord
)

# Short description shown on each module card
MODULE_DESCRIPTIONS = {
    'WasteRequest': 'Track pickup requests and their status.',
    'Feedback': 'Read feedback submitted by users.',
    'Staff': 'Manage the staff members who do pickups.',
    'PickupAssignment': 'See which staff member is assigned to which request.',
    'RecyclingCenter': 'Manage recycling centers and their contact details.',
    'RecyclingRecord': 'Keep a record of waste recycled at each center.',
    'User': 'Manage user accounts.',
    'Group': 'Manage user groups such as Admin, Staff and User.',
}


# Small icon shown on each module card
MODULE_ICONS = {
    'WasteRequest': '🗑️',
    'Feedback': '💬',
    'Staff': '🧑‍🔧',
    'PickupAssignment': '📋',
    'RecyclingCenter': '🏭',
    'RecyclingRecord': '♻️',
    'User': '👤',
    'Group': '👥',
}


def make_bars(rows):
    """Turn [(label, number), ...] into [{label, count, percent}, ...] for the bar charts."""
    biggest = max([float(number) for label, number in rows] + [1])
    return [
        {
            'label': label,
            'count': float(number),
            'percent': round(float(number) * 100 / biggest)
        }
        for label, number in rows
    ]


def get_overview_stats():
    """The boxes at the top of the dashboard."""

    # Requests that are not completed yet
    open_requests = WasteRequest.objects.exclude(status='Completed')

    # Requests the admin has already given to a staff member
    assigned_ids = PickupAssignment.objects.values('request_id')

    yet_to_assign = open_requests.exclude(id__in=assigned_ids).count()
    awaiting_pickup = open_requests.filter(id__in=assigned_ids).count()

    total_recycled = RecyclingRecord.objects.aggregate(
        total=Sum('quantity')
    )['total'] or 0

    return [
        {'label': 'Total Requests',
         'value': WasteRequest.objects.count(),
         'note': 'All pickup requests',
         'icon': '📥', 'color': 'blue', 'link': '#requests'},

        {'label': 'Yet to be Assigned',
         'value': yet_to_assign,
         'note': 'Waiting for the admin to pick a staff member',
         'icon': '⏳', 'color': 'amber', 'link': '#requests'},

        {'label': 'Assigned - Not Yet Picked Up',
         'value': awaiting_pickup,
         'note': 'Waiting for the staff to complete',
         'icon': '🚚', 'color': 'purple', 'link': '#requests'},

        {'label': 'Completed',
         'value': WasteRequest.objects.filter(status='Completed').count(),
         'note': 'Collected and recycled',
         'icon': '✅', 'color': 'green', 'link': '#requests'},

        {'label': 'Total Recycled',
         'value': str(round(float(total_recycled), 2)) + ' kg',
         'note': 'Across all recycling centers',
         'icon': '♻️', 'color': 'teal', 'link': '#recycling'},

        {'label': 'Active Staff',
         'value': Staff.objects.filter(is_active=True).count(),
         'note': 'Staff who can log in',
         'icon': '🧑‍🔧', 'color': 'slate', 'link': '#staff'},
    ]


def get_recycling_stats():
    """Numbers and bar charts for the Recycling Statistics section."""

    records = RecyclingRecord.objects

    # Group by waste type (ignoring capital letters, so Plastic = plastic)
    by_type = list(
        records.annotate(kind=Lower('waste_type'))
        .values_list('kind')
        .annotate(total=Sum('quantity'))
        .order_by('kind')
    )

    by_center = list(
        records.values_list('center__center_name')
        .annotate(total=Sum('quantity'))
        .order_by('center__center_name')
    )

    return {
        'type_bars': make_bars([(kind.capitalize(), total) for kind, total in by_type]),
        'center_bars': make_bars(by_center),
        'record_count': records.count(),
        'center_count': RecyclingCenter.objects.count(),
    }


def get_module_cards(request):
    """
    One card per Django admin model (Add New / View All).
    Only for logged-in people who can use the Django admin.
    """

    if not request.user.is_staff:
        return []

    models_by_name = {m._meta.object_name: m for m in apps.get_models()}

    app_list = admin.site.get_app_list(request)

    # Show our own "waste" app first, then the login/user models
    app_list = sorted(app_list, key=lambda app: app['app_label'] != 'waste')

    modules = []

    for app in app_list:
        for model in app['models']:
            model_class = models_by_name.get(model['object_name'])
            modules.append({
                'name': model['name'],
                'description': MODULE_DESCRIPTIONS.get(model['object_name'], ''),
                'icon': MODULE_ICONS.get(model['object_name'], '📁'),
                'count': model_class.objects.count() if model_class else 0,
                # View All opens the same table (with its options) as on the dashboard
                'list_url': reverse(
                    'admin_module',
                    args=[model['object_name'].lower()]
                ),
            })

    return modules
