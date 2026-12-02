CLEAN CITY - HOW TO RUN (Windows PowerShell)

    cd cleancity_project
    .\venv\Scripts\activate
    python manage.py runserver

If activate fails, create a new venv:  python -m venv venv2 ; .\venv2\Scripts\activate ; pip install django
(Run  python manage.py migrate  once if Django ever says there are unapplied migrations.)

PAGES
    http://127.0.0.1:8000/                 Home (aim, facts, how it works)
    http://127.0.0.1:8000/signup/          User sign up
    http://127.0.0.1:8000/login/           User login   -> Request Pickup page + feedback
    http://127.0.0.1:8000/staff-login/     Staff login  -> Staff dashboard
    http://127.0.0.1:8000/admin-dashboard/ Admin dashboard (admin / superuser login) - the ONE admin home page
    http://127.0.0.1:8000/django-admin/    Redirects to the admin dashboard (its Add/View pages are opened from the cards)

WORKFLOW
    1. Admin adds a Recycling Center and Staff (Staff form also creates the staff login).
    2. User signs up, logs in and submits a pickup request.
    3. Admin dashboard: choose staff + recycling center + pickup date -> Assign (status = Scheduled).
    4. Staff logs in at /staff-login/, collects the waste, and when the recycling center has received it
       enters the recycled quantity and clicks "Mark as Completed".
    5. The request becomes Completed (visible on the user's page) and a Recycling Record is added.

Need an admin login?   python manage.py createsuperuser
