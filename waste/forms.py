import re

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User, Group
from django.contrib.auth.password_validation import validate_password
from django.utils import timezone
from .models import WasteRequest, Staff, RecyclingCenter

# Waste types users can choose from
WASTE_TYPES = [
    ('', 'Select Waste Type'),
    ('Plastic', 'Plastic'),
    ('Paper', 'Paper'),
    ('Organic', 'Organic'),
    ('E-waste', 'E-waste'),
    ('Glass', 'Glass'),
    ('Other', 'Other'),
]

# Phone numbers: 10 to 15 digits, optional + at the start
PHONE_PATTERN = r'^\+?\d{10,15}$'


# ---------------------------------------------------------------
# SIGNUP FORM (normal users)
# ---------------------------------------------------------------
class SignupForm(UserCreationForm):

    email = forms.EmailField()

    class Meta:
        model = User

        fields = ['username', 'email', 'password1', 'password2']

    # Validate Email (one account per email)
    def clean_email(self):

        email = self.cleaned_data.get('email').strip().lower()

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")

        return email

    # Validate Username
    def clean_username(self):

        username = self.cleaned_data.get('username').strip()

        if len(username) < 3:
            raise forms.ValidationError("Username must be at least 3 characters long.")

        return super().clean_username()


# ---------------------------------------------------------------
# WASTE REQUEST FORM (users)
# ---------------------------------------------------------------
class WasteRequestForm(forms.ModelForm):

    class Meta:
        model = WasteRequest

        fields = [
            'name',
            'email',
            'address',
            'waste_type',
            'quantity',
            'preferred_date',
            'description'
        ]

        widgets = {
            'waste_type': forms.Select(choices=WASTE_TYPES),

            'quantity': forms.NumberInput(
                attrs={'min': '0.1', 'max': '1000', 'step': '0.1'}
            ),

            'preferred_date': forms.DateInput(
                format='%Y-%m-%d',
                attrs={
                    'type': 'date',
                    'id': 'preferred_date'
                }
            ),

            'description': forms.Textarea(
                attrs={'rows': 3}
            ),
        }

    # Validate Name
    def clean_name(self):

        name = self.cleaned_data.get('name').strip()

        if len(name) < 2:
            raise forms.ValidationError("Please enter your name.")

        return name

    # Validate Address
    def clean_address(self):

        address = self.cleaned_data.get('address').strip()

        if len(address) < 5:
            raise forms.ValidationError("Please enter your full address.")

        return address

    # Validate Waste Type
    def clean_waste_type(self):

        waste_type = self.cleaned_data.get('waste_type')

        allowed_types = [value for value, label in WASTE_TYPES if value]

        if waste_type not in allowed_types:
            raise forms.ValidationError("Please select a valid waste type.")

        return waste_type

    # Validate Quantity
    def clean_quantity(self):

        quantity = self.cleaned_data.get('quantity')

        if quantity <= 0:
            raise forms.ValidationError("Quantity must be greater than zero.")

        if quantity > 1000:
            raise forms.ValidationError("Quantity cannot be more than 1000 kg.")

        return quantity

    # Validate Preferred Date
    def clean_preferred_date(self):

        preferred_date = self.cleaned_data.get('preferred_date')

        # When editing, only check the date if it was changed
        if 'preferred_date' in self.changed_data:

            if preferred_date <= timezone.localdate():
                raise forms.ValidationError(
                    "Please select a future pickup date."
                )

        return preferred_date


# ---------------------------------------------------------------
# STAFF FORM (admin adds staff + creates their login)
# ---------------------------------------------------------------
class StaffForm(forms.ModelForm):

    # Login details for the staff member
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'placeholder': 'Enter login username'})
    )

    password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={'placeholder': 'Enter login password'}),
        help_text='Leave blank to keep the current password (when editing).'
    )

    class Meta:
        model = Staff

        fields = [
            'name',
            'employee_id',
            'phone'
        ]

        widgets = {
            'name': forms.TextInput(attrs={
                'placeholder': 'Enter staff name'
            }),

            'employee_id': forms.TextInput(attrs={
                'placeholder': 'Enter employee ID'
            }),

            'phone': forms.TextInput(attrs={
                'placeholder': 'Enter phone number'
            }),
        }

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        # When editing, show the current username
        if self.instance.pk and self.instance.user:
            self.fields['username'].initial = self.instance.user.username

    # Validate Name
    def clean_name(self):

        name = self.cleaned_data.get('name').strip()

        if len(name) < 2:
            raise forms.ValidationError("Please enter the staff name.")

        return name

    # Validate Employee ID
    def clean_employee_id(self):

        employee_id = self.cleaned_data.get('employee_id').strip().upper()

        if not re.match(r'^[A-Z0-9-]{3,20}$', employee_id):
            raise forms.ValidationError(
                "Employee ID can only have letters, numbers and '-' (3 to 20 characters)."
            )

        return employee_id

    # Validate Phone
    def clean_phone(self):

        phone = self.cleaned_data.get('phone').strip().replace(' ', '')

        if not re.match(PHONE_PATTERN, phone):
            raise forms.ValidationError("Enter a valid phone number (10 to 15 digits).")

        return phone

    # Validate Username
    def clean_username(self):

        username = self.cleaned_data.get('username').strip()

        if not re.match(r'^[\w.@+-]{3,150}$', username):
            raise forms.ValidationError(
                "Username must be at least 3 characters (letters, numbers and @ . + - _ only)."
            )

        # Username must not belong to another account
        existing = User.objects.filter(username__iexact=username)

        if self.instance.pk and self.instance.user:
            existing = existing.exclude(pk=self.instance.user.pk)

        if existing.exists():
            raise forms.ValidationError("This username is already taken.")

        return username

    # Validate Password
    def clean_password(self):

        password = self.cleaned_data.get('password')

        has_login = self.instance.pk and self.instance.user

        # A new login needs a password
        if not password and not has_login:
            raise forms.ValidationError("Please enter a password for the staff login.")

        if password:
            validate_password(password)

        return password

    # Save staff + login account
    def save(self, commit=True):

        staff = super().save(commit=False)

        username = self.cleaned_data['username']
        password = self.cleaned_data['password']

        if staff.user:
            # Update existing login
            login_user = staff.user
            login_user.username = username
            if password:
                login_user.set_password(password)
            login_user.save()
        else:
            # Create a new login
            login_user = User.objects.create_user(username=username, password=password)
            staff_group, created = Group.objects.get_or_create(name='Staff')
            login_user.groups.add(staff_group)
            staff.user = login_user

        # Keep the login in step with Active / Inactive
        login_user.is_active = staff.is_active
        login_user.save()

        if commit:
            staff.save()

        return staff


# ---------------------------------------------------------------
# RECYCLING CENTER FORM (admin)
# ---------------------------------------------------------------
class CenterForm(forms.ModelForm):

    class Meta:
        model = RecyclingCenter

        fields = [
            'center_name',
            'address',
            'contact_number'
        ]

        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
        }

    def clean_center_name(self):

        name = self.cleaned_data.get('center_name').strip()

        if len(name) < 3:
            raise forms.ValidationError("Center name must be at least 3 characters.")

        return name

    def clean_address(self):

        address = self.cleaned_data.get('address').strip()

        if len(address) < 5:
            raise forms.ValidationError("Please enter the full address.")

        return address

    def clean_contact_number(self):

        phone = self.cleaned_data.get('contact_number').strip().replace(' ', '')

        if not re.match(PHONE_PATTERN, phone):
            raise forms.ValidationError("Enter a valid contact number (10 to 15 digits).")

        return phone


# ---------------------------------------------------------------
# ASSIGN FORM (admin gives a request to a staff member + center)
# ---------------------------------------------------------------
class AssignForm(forms.Form):

    staff = forms.ModelChoiceField(
        queryset=Staff.objects.filter(is_active=True),
        error_messages={'required': 'Please select a staff member.',
                        'invalid_choice': 'Please select an active staff member.'}
    )

    center = forms.ModelChoiceField(
        queryset=RecyclingCenter.objects.filter(is_active=True),
        error_messages={'required': 'Please select a recycling center.',
                        'invalid_choice': 'Please select an active recycling center.'}
    )

    scheduled_date = forms.DateField(
        error_messages={'required': 'Please select a pickup date.'}
    )

    def clean_scheduled_date(self):

        scheduled_date = self.cleaned_data.get('scheduled_date')

        if scheduled_date < timezone.localdate():
            raise forms.ValidationError("Scheduled date cannot be in the past.")

        return scheduled_date


# ---------------------------------------------------------------
# COMPLETE FORM (staff confirms the recycling center received the waste)
# ---------------------------------------------------------------
class CompleteForm(forms.Form):

    quantity = forms.DecimalField(max_digits=8, decimal_places=2)

    def __init__(self, *args, max_quantity=None, **kwargs):

        super().__init__(*args, **kwargs)

        self.max_quantity = max_quantity

    def clean_quantity(self):

        quantity = self.cleaned_data.get('quantity')

        if quantity <= 0:
            raise forms.ValidationError("Recycled quantity must be greater than zero.")

        if self.max_quantity is not None and quantity > self.max_quantity:
            raise forms.ValidationError(
                "Recycled quantity cannot be more than the requested "
                + str(self.max_quantity) + " kg."
            )

        return quantity
