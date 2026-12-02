from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import Group, User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.db.models import Sum
from django.http import JsonResponse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from functools import wraps
from .models import (
    WasteRequest,
    Feedback,
    Staff,
    PickupAssignment,
    RecyclingCenter,
    RecyclingRecord
)
from .dashboard import get_overview_stats, get_recycling_stats, get_module_cards
from .forms import (
    SignupForm,
    WasteRequestForm,
    StaffForm,
    CenterForm,
    AssignForm,
    CompleteForm
)


# ---------------------------------------------------------------
# ROLE HELPERS
# There are 3 roles: Admin, Staff and User
# ---------------------------------------------------------------
def is_admin_user(user):
    return user.is_superuser or user.groups.filter(name='Admin').exists()


def get_staff_member(user):
    """Return the active Staff record of this login, or None."""
    if not user.groups.filter(name='Staff').exists():
        return None
    return Staff.objects.filter(user=user, is_active=True).first()


def show_form_errors(request, form):
    """Show every form error as a red message (used by POST-only forms)."""
    for field, errors in form.errors.items():
        for error in errors:
            messages.error(request, error)


# ---------------------------------------------------------------
# ACCESS CHECKS (decorators)
# ---------------------------------------------------------------
def admin_required(view_function):

    @wraps(view_function)
    @login_required
    def wrapper(request, *args, **kwargs):

        if is_admin_user(request.user):

            return view_function(request, *args, **kwargs)

        return render(request, 'waste/access_denied.html', status=403)

    return wrapper


def staff_required(view_function):

    @wraps(view_function)
    @login_required
    def wrapper(request, *args, **kwargs):

        staff_member = get_staff_member(request.user)

        if staff_member is not None:

            request.staff_member = staff_member

            return view_function(request, *args, **kwargs)

        return render(request, 'waste/access_denied.html', status=403)

    return wrapper


def user_required(view_function):

    @wraps(view_function)
    @login_required
    def wrapper(request, *args, **kwargs):

        if request.user.groups.filter(name='User').exists():

            return view_function(request, *args, **kwargs)

        return render(request, 'waste/access_denied.html', status=403)

    return wrapper


# ---------------------------------------------------------------
# HOME PAGE
# ---------------------------------------------------------------
def home(request):

    # Show the logged-in person's own link in the menu
    role = None

    if request.user.is_authenticated:

        if is_admin_user(request.user):
            role = 'admin'
        elif get_staff_member(request.user):
            role = 'staff'
        else:
            role = 'user'

    return render(request, 'waste/index.html', {'role': role})


# ---------------------------------------------------------------
# SIGNUP PAGE (normal users only)
# ---------------------------------------------------------------
def signup_view(request):

    if request.method == 'POST':

        form = SignupForm(request.POST)

        if form.is_valid():

            user = form.save()

            # Add new user to User group
            user_group, created = Group.objects.get_or_create(name='User')

            user.groups.add(user_group)

            messages.success(request, 'Registration successful! Please login.')

            return redirect('login')

    else:

        form = SignupForm()

    return render(request, 'waste/signup.html', {'form': form})


# ---------------------------------------------------------------
# LOGIN PAGES
# /login/        -> User login   (admins can use it too)
# /staff-login/  -> Staff login  (admins can use it too)
# ---------------------------------------------------------------
def login_view(request, staff_login=False):

    if request.method == 'POST':

        form = AuthenticationForm(request, data=request.POST)

        if form.is_valid():

            user = form.get_user()

            # Admin
            if is_admin_user(user):

                login(request, user)
                return redirect('admin_dashboard')

            # Staff
            if get_staff_member(user):

                if staff_login:
                    login(request, user)
                    return redirect('staff_dashboard')

                form.add_error(None, 'This is a staff account. Please use the Staff Login page.')

            # Normal user
            elif user.groups.filter(name='User').exists():

                if not staff_login:
                    login(request, user)
                    return redirect('request_pickup')

                form.add_error(None, 'This is not a staff account. Please use the User Login page.')

            else:

                return render(request, 'waste/access_denied.html', status=403)

    else:

        form = AuthenticationForm()

    return render(request, 'waste/login.html', {
        'form': form,
        'staff_login': staff_login
    })


# ---------------------------------------------------------------
# LOGOUT
# ---------------------------------------------------------------
@login_required
def logout_view(request):

    if request.method == 'POST':

        logout(request)

        return redirect('login')

    return redirect('home')


# ---------------------------------------------------------------
# FEEDBACK CHECK (used by both feedback forms)
# ---------------------------------------------------------------
def check_feedback(comment):
    """Return an error message, or None if the feedback is fine."""

    if len(comment) < 5:
        return 'Feedback must be at least 5 characters long.'

    if len(comment) > 1000:
        return 'Feedback cannot be longer than 1000 characters.'

    return None


# ---------------------------------------------------------------
# USER PAGE: request pickup + track requests + feedback
# ---------------------------------------------------------------
@user_required
def request_pickup(request):

    if request.method == 'POST':

        # Check if the user is submitting feedback
        if request.POST.get('form_type') == 'feedback':

            comment = request.POST.get('comment', '').strip()

            error = check_feedback(comment)

            if error:
                messages.error(request, error)
            else:
                Feedback.objects.create(
                    user=request.user,
                    comment=comment
                )

                messages.success(request, 'Your feedback has been submitted successfully!')

            return redirect('request_pickup')

        # Otherwise, submit a pickup request using ModelForm
        else:

            form = WasteRequestForm(request.POST)

            if form.is_valid():

                pickup = form.save(commit=False)

                pickup.user = request.user

                pickup.save()

                messages.success(
                    request,
                    'Your pickup request has been submitted successfully!'
                )

                return redirect('request_pickup')

    else:
        form = WasteRequestForm()

    user_requests = WasteRequest.objects.filter(
        user=request.user
    ).order_by('-created_at')

    return render(request, 'waste/request.html', {
        'user_requests': user_requests,
        'form': form
    })


# FEEDBACK USING FETCH API
@user_required
@require_POST
def submit_feedback(request):

    comment = request.POST.get('comment', '').strip()

    error = check_feedback(comment)

    if error:

        return JsonResponse({
            'success': False,
            'message': error
        }, status=400)

    Feedback.objects.create(
        user=request.user,
        comment=comment
    )

    return JsonResponse({
        'success': True,
        'message': 'Your feedback has been submitted successfully!'
    })


# ---------------------------------------------------------------
# ADMIN DASHBOARD
# ---------------------------------------------------------------
def safe_next(request):
    """Where to go back to after an action (only pages of this site are allowed)."""
    target = request.POST.get('next', '')
    if target and url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}):
        return target
    return 'admin_dashboard'


def get_table_data(request):
    """The records shown in the dashboard tables (shared by the dashboard and the View All pages)."""

    # All pickup requests (with the staff and center they were given to)
    requests = WasteRequest.objects.all().order_by('-created_at')

    return {
        'requests': requests,

        # Only active staff / centers can be given new pickups
        'active_staff': Staff.objects.filter(is_active=True).order_by('name'),
        'active_centers': RecyclingCenter.objects.filter(is_active=True).order_by('center_name'),

        'feedbacks': Feedback.objects.select_related('user').order_by('-created_at'),
        'staff_members': Staff.objects.all().order_by('name'),
        'assignments': PickupAssignment.objects.select_related(
            'request', 'staff', 'center'
        ).order_by('-assigned_date'),
        'centers': RecyclingCenter.objects.all().order_by('center_name'),
        'recycling_records': RecyclingRecord.objects.select_related(
            'center'
        ).order_by('-recycled_date', '-id'),
        'groups': Group.objects.all().order_by('name'),
        'users': User.objects.all().order_by('username'),
        'today': timezone.localdate(),
    }


@admin_required
def admin_dashboard(request):

    # Calculate collected waste for each waste type
    statistics = WasteRequest.objects.filter(
        status='Completed'
    ).values('waste_type').annotate(
        total=Sum('quantity')
    )

    # Calculate total collected waste
    total_waste = WasteRequest.objects.filter(
        status='Completed'
    ).aggregate(total=Sum('quantity'))['total'] or 0

    context = get_table_data(request)
    context.update({
        'statistics': statistics,
        'total_waste': total_waste,
        'stats': get_overview_stats(),
        'recycling': get_recycling_stats(),
        'modules': get_module_cards(request),
    })

    return render(request, 'waste/admin.html', context)


# ADMIN: "View All" of one module card -> the same table and options
# that are shown on the dashboard, on a page of its own
MODULE_PAGES = {
    'feedback': ('Feedbacks', 'waste/partials/feedback_table.html'),
    'pickupassignment': ('Pickup Assignments', 'waste/partials/assignments_table.html'),
    'recyclingcenter': ('Recycling Centers', 'waste/partials/centers_table.html'),
    'recyclingrecord': ('Recycling Records', 'waste/partials/records_table.html'),
    'staff': ('Staff Management', 'waste/partials/staff_table.html'),
    'wasterequest': ('All Waste Pickup Requests', 'waste/partials/requests_table.html'),
    'group': ('Groups', 'waste/partials/groups_table.html'),
    'user': ('Users', 'waste/partials/users_table.html'),
}


@admin_required
def admin_module(request, module):

    if module not in MODULE_PAGES:
        return redirect('admin_dashboard')

    title, partial = MODULE_PAGES[module]

    context = get_table_data(request)
    context.update({'title': title, 'partial': partial})

    return render(request, 'waste/admin_module.html', context)


# ADMIN: give a request to a staff member and a recycling center
@admin_required
@require_POST
def assign_request(request, request_id):

    pickup_request = get_object_or_404(WasteRequest, id=request_id)

    if pickup_request.status == 'Completed':
        messages.error(request, 'This request is already completed.')
        return redirect('admin_dashboard')

    form = AssignForm(request.POST)

    if form.is_valid():

        # Do everything together, or nothing at all
        with transaction.atomic():

            # A request has only one assignment: remove the old one (if any)
            PickupAssignment.objects.filter(request=pickup_request).delete()

            PickupAssignment.objects.create(
                request=pickup_request,
                staff=form.cleaned_data['staff'],
                center=form.cleaned_data['center']
            )

            pickup_request.scheduled_date = form.cleaned_data['scheduled_date']
            pickup_request.status = 'Scheduled'
            pickup_request.save()

        messages.success(
            request,
            'Request assigned to ' + form.cleaned_data['staff'].name + ' successfully!'
        )

    else:
        show_form_errors(request, form)

    return redirect('admin_dashboard')


# ADMIN: add a new staff member (and their login)
@admin_required
def add_staff(request):

    if request.method == 'POST':
        form = StaffForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(request, 'Staff member added successfully!')
            return redirect('admin_dashboard')

    else:
        form = StaffForm()

    return render(request, 'waste/staff_form.html', {
        'form': form,
        'title': 'Add Staff Member',
        'button_text': 'Add Staff'
    })


# ADMIN: edit an existing staff member
@admin_required
def edit_staff(request, staff_id):

    staff = get_object_or_404(Staff, id=staff_id)

    if request.method == 'POST':
        form = StaffForm(request.POST, instance=staff)

        if form.is_valid():
            form.save()
            messages.success(request, 'Staff details updated successfully!')
            return redirect('admin_dashboard')

    else:
        form = StaffForm(instance=staff)

    return render(request, 'waste/staff_form.html', {
        'form': form,
        'title': 'Edit Staff Member',
        'button_text': 'Save Changes'
    })


# ADMIN: deactivate a staff member (they can no longer login)
@admin_required
@require_POST
def deactivate_staff(request, staff_id):

    staff = get_object_or_404(Staff, id=staff_id)

    staff.is_active = False
    staff.save()

    if staff.user:
        staff.user.is_active = False
        staff.user.save()

    messages.success(request, 'Staff member deactivated successfully!')

    return redirect('admin_dashboard')


# ADMIN: activate a staff member again
@admin_required
@require_POST
def activate_staff(request, staff_id):

    staff = get_object_or_404(Staff, id=staff_id)

    staff.is_active = True
    staff.save()

    if staff.user:
        staff.user.is_active = True
        staff.user.save()

    messages.success(request, 'Staff member activated successfully!')

    return redirect('admin_dashboard')


# ADMIN: add a recycling center
@admin_required
def add_center(request):

    if request.method == 'POST':
        form = CenterForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(request, 'Recycling center added successfully!')
            return redirect('admin_dashboard')

    else:
        form = CenterForm()

    return render(request, 'waste/staff_form.html', {
        'form': form,
        'title': 'Add Recycling Center',
        'button_text': 'Add Center'
    })


# ADMIN: edit an existing recycling center
@admin_required
def edit_center(request, center_id):

    center = get_object_or_404(RecyclingCenter, id=center_id)

    if request.method == 'POST':
        form = CenterForm(request.POST, instance=center)

        if form.is_valid():
            form.save()
            messages.success(request, 'Recycling center updated successfully!')
            return redirect('admin_dashboard')

    else:
        form = CenterForm(instance=center)

    return render(request, 'waste/staff_form.html', {
        'form': form,
        'title': 'Edit Recycling Center',
        'button_text': 'Save Changes'
    })


# ADMIN: deactivate a recycling center (it can no longer be chosen for pickups)
@admin_required
@require_POST
def deactivate_center(request, center_id):

    center = get_object_or_404(RecyclingCenter, id=center_id)
    center.is_active = False
    center.save()

    messages.success(request, 'Recycling center deactivated successfully!')

    return redirect(safe_next(request))


# ADMIN: activate a recycling center again
@admin_required
@require_POST
def activate_center(request, center_id):

    center = get_object_or_404(RecyclingCenter, id=center_id)
    center.is_active = True
    center.save()

    messages.success(request, 'Recycling center activated successfully!')

    return redirect(safe_next(request))


# ---------------------------------------------------------------
# STAFF DASHBOARD
# ---------------------------------------------------------------
@staff_required
def staff_dashboard(request):

    staff = request.staff_member

    # Show a pickup only after the admin has set its pickup date
    my_assignments = PickupAssignment.objects.filter(
        staff=staff,
        request__scheduled_date__isnull=False
    ).select_related('request', 'center').order_by('request__scheduled_date', 'id')

    # Pickups still to be done, and pickups already completed
    to_do = [a for a in my_assignments if a.request.status != 'Completed']
    completed = [a for a in my_assignments if a.request.status == 'Completed']

    return render(request, 'waste/staff_dashboard.html', {
        'staff': staff,
        'to_do': to_do,
        'completed': completed
    })


# STAFF: waste reached the recycling center -> mark Completed
@staff_required
@require_POST
def complete_pickup(request, assignment_id):

    # A staff member can only complete their own assignments
    assignment = get_object_or_404(
        PickupAssignment,
        id=assignment_id,
        staff=request.staff_member,
        request__scheduled_date__isnull=False
    )

    pickup_request = assignment.request

    if pickup_request.status == 'Completed':
        messages.error(request, 'This pickup is already completed.')
        return redirect('staff_dashboard')

    if assignment.center is None:
        messages.error(request, 'No recycling center is assigned. Please contact the admin.')
        return redirect('staff_dashboard')

    form = CompleteForm(request.POST, max_quantity=pickup_request.quantity)

    if form.is_valid():

        with transaction.atomic():

            # 1. Request becomes Completed (the user sees this too)
            pickup_request.status = 'Completed'
            pickup_request.save()

            # 2. Recycling center record is updated
            RecyclingRecord.objects.create(
                center=assignment.center,
                waste_type=pickup_request.waste_type,
                quantity=form.cleaned_data['quantity'],
                recycled_date=timezone.localdate()
            )

        messages.success(request, 'Pickup marked as completed and recycling record added!')

    else:
        show_form_errors(request, form)

    return redirect('staff_dashboard')


# ---------------------------------------------------------------
# EDIT / DELETE PICKUP REQUEST
# ---------------------------------------------------------------
@login_required
def edit_request(request, request_id):

    pickup_request = get_object_or_404(WasteRequest, id=request_id)

    is_admin = is_admin_user(request.user)

    # Normal users can edit only their own Pending requests
    if not is_admin:
        if pickup_request.user != request.user or pickup_request.status != 'Pending':
            return render(request, 'waste/access_denied.html', status=403)

    if request.method == 'POST':

        form = WasteRequestForm(request.POST, instance=pickup_request)

        if form.is_valid():

            form.save()

            messages.success(request, 'Pickup request updated successfully!')

            if is_admin:
                return redirect('admin_dashboard')
            else:
                return redirect('request_pickup')

    else:
        form = WasteRequestForm(instance=pickup_request)

    return render(request, 'waste/edit_request.html', {
        'form': form,
        'is_admin': is_admin
    })


@login_required
def delete_request(request, request_id):

    pickup_request = get_object_or_404(WasteRequest, id=request_id)

    is_admin = is_admin_user(request.user)

    # Normal users can delete only their own Pending requests
    if not is_admin:
        if pickup_request.user != request.user or pickup_request.status != 'Pending':
            return render(request, 'waste/access_denied.html', status=403)

    # Delete only when the Delete button is submitted
    if request.method == 'POST':
        pickup_request.delete()

        messages.success(request, 'Pickup request deleted successfully!')

    return redirect('admin_dashboard' if is_admin else 'request_pickup')