from django.db import models
from django.contrib.auth.models import User


class WasteRequest(models.Model):

    # Link request to the logged-in user
    user = models.ForeignKey(User, on_delete=models.CASCADE)

    # User Details
    name = models.CharField(max_length=100)
    email = models.EmailField()
    address = models.TextField()

    staff_members = models.ManyToManyField(
    'Staff',
    through='PickupAssignment',
    blank=True,
    related_name='pickup_requests'
)

    # Waste Details
    waste_type = models.CharField(max_length=50)
    quantity = models.DecimalField(max_digits=8, decimal_places=2)

    # Pickup Details
    preferred_date = models.DateField()
    description = models.TextField(blank=True)

    # Admin Details
    scheduled_date = models.DateField(null=True, blank=True)

    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Scheduled', 'Scheduled'),
        ('Completed', 'Completed'),
    ]

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Pending',
        db_default='Pending'
    )

    # Date when request was submitted
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [
            models.CheckConstraint(
              condition=models.Q(quantity__gt=0),
              name='waste_request_quantity_positive'
            )
        ]

    def __str__(self):
        return self.name + " - " + self.waste_type

class Feedback(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user.username + " - Feedback"


# STAFF DETAILS
class Staff(models.Model):
    name = models.CharField(max_length=100)
    employee_id = models.CharField(max_length=20, unique=True)
    phone = models.CharField(max_length=15)

    # Check whether staff member is active
    is_active = models.BooleanField(default=True, db_default=True)

    # Login account of this staff member (created by the admin)
    user = models.OneToOneField(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='staff_profile'
    )

    def __str__(self):
        return self.name


# PICKUP ASSIGNMENT
class PickupAssignment(models.Model):

    request = models.ForeignKey(
        WasteRequest,
        on_delete=models.CASCADE
    )

    staff = models.ForeignKey(
        Staff,
        on_delete=models.CASCADE
    )
    center = models.ForeignKey(
        "RecyclingCenter",
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    assigned_date = models.DateField(auto_now_add=True)

    def __str__(self):
        return self.staff.name + " - Request " + str(self.request.id)


# RECYCLING CENTER DETAILS
class RecyclingCenter(models.Model):

    center_name = models.CharField(max_length=100)

    address = models.TextField()

    contact_number = models.CharField(max_length=15)

    # Inactive centers cannot be chosen for new pickups
    is_active = models.BooleanField(default=True, db_default=True)

    def __str__(self):
        return self.center_name


# RECYCLING RECORDS
class RecyclingRecord(models.Model):

    

    center = models.ForeignKey(
        RecyclingCenter,
        on_delete=models.CASCADE
    )

    waste_type = models.CharField(max_length=50)

    quantity = models.DecimalField(
        max_digits=8,
        decimal_places=2
    )

    recycled_date = models.DateField()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0),
                name='recycling_quantity_positive'
            )
        ]

    def __str__(self):
        return self.waste_type + " - " + str(self.quantity) + " kg"