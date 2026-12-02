
from django.contrib import admin
from django.shortcuts import redirect
from .models import (
    WasteRequest,
    Feedback,
    Staff,
    PickupAssignment,
    RecyclingCenter,
    RecyclingRecord
)

# Register models in Django Admin
admin.site.register(WasteRequest)
admin.site.register(Feedback)
admin.site.register(Staff)
admin.site.register(PickupAssignment)
admin.site.register(RecyclingCenter)
admin.site.register(RecyclingRecord)

# Names shown at the top of the Django admin pages
admin.site.site_header = "Clean City Admin"
admin.site.site_title = "Clean City Admin"
admin.site.index_title = "Manage Clean City data"


# The Django admin home page and the Admin Dashboard are now ONE page.
# Opening /django-admin/ simply takes you to the Admin Dashboard.
def index_goes_to_dashboard(request, extra_context=None):
    return redirect('admin_dashboard')


admin.site.index = index_goes_to_dashboard
