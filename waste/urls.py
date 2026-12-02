from django.urls import path
from . import views

urlpatterns = [

    # Home Page
    path('', views.home, name='home'),

    # User Pages
    path('request/', views.request_pickup, name='request_pickup'),
    path('submit-feedback/', views.submit_feedback, name='submit_feedback'),

    # Admin Page
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('assign-request/<int:request_id>/', views.assign_request, name='assign_request'),

    # Staff Pages
    path('staff-dashboard/', views.staff_dashboard, name='staff_dashboard'),
    path('complete-pickup/<int:assignment_id>/', views.complete_pickup, name='complete_pickup'),

    # Authentication Pages
    path('signup/', views.signup_view, name='signup'),
    path('login/', views.login_view, name='login'),
    path('staff-login/', views.login_view, {'staff_login': True}, name='staff_login'),
    path('logout/', views.logout_view, name='logout'),

    # CRUD operations
    path('edit-request/<int:request_id>/', views.edit_request, name='edit_request'),
    path('delete-request/<int:request_id>/', views.delete_request, name='delete_request'),

    # Staff Management
    path('add-staff/', views.add_staff, name='add_staff'),
    path('edit-staff/<int:staff_id>/', views.edit_staff, name='edit_staff'),
    path('deactivate-staff/<int:staff_id>/', views.deactivate_staff, name='deactivate_staff'),
    path('activate-staff/<int:staff_id>/', views.activate_staff, name='activate_staff'),

    # Recycling Centers
    path('add-center/', views.add_center, name='add_center'),
    path('edit-center/<int:center_id>/', views.edit_center, name='edit_center'),
    path('deactivate-center/<int:center_id>/', views.deactivate_center, name='deactivate_center'),
    path('activate-center/<int:center_id>/', views.activate_center, name='activate_center'),

    # "View All" page of one module card on the admin dashboard
    path('admin-dashboard/module/<slug:module>/', views.admin_module, name='admin_module'),

]
