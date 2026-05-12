from django.db import models
from django.conf import settings

class Booking(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    STAGE_CHOICES = [
        ('requested', 'Requested'),
        ('on_the_way', 'On the way'),
        ('arrived', 'Arrived'),
        ('working', 'Working'),
        ('completed', 'Completed'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='bookings')
    worker = models.ForeignKey('workers.Worker', on_delete=models.CASCADE, related_name='bookings')
    address = models.ForeignKey('accounts.Address', on_delete=models.SET_NULL, null=True)
    scheduled_at = models.DateTimeField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    stage = models.CharField(max_length=20, choices=STAGE_CHOICES, default='requested')
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        try:
            worker_name = self.worker.name if self.worker else "Deleted Worker"
        except Exception:
            worker_name = f"Deleted Worker (ID: {self.worker_id})"
        return f"Booking #{self.id} - {self.user.email} with {worker_name}"
