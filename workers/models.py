from django.db import models
from django.conf import settings
from services.models import Category

class Worker(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='workers')
    mode = models.CharField(max_length=20, default='worker')
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='worker_profile',
    )
    name = models.CharField(max_length=255)
    avatar = models.ImageField(upload_to='worker_avatars/', null=True, blank=True)
    bio = models.TextField(null=True, blank=True)
    skills = models.TextField(null=True, blank=True)
    hourly_rate = models.DecimalField(max_digits=10, decimal_places=2)
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.00)
    trust_score = models.IntegerField(default=0) # Percentage 0-100
    jobs_completed = models.IntegerField(default=0)
    is_verified = models.BooleanField(default=False)
    is_online = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        try:
            category_name = self.category.name if self.category else "Unknown Category"
        except Exception:
            category_name = "Unknown Category"
        return f"{self.name} - {category_name}"

    class Meta:
        db_table = 'services_worker'

class WorkerGallery(models.Model):
    worker = models.ForeignKey(Worker, on_delete=models.CASCADE, related_name='gallery')
    image = models.ImageField(upload_to='worker_gallery/')
    description = models.CharField(max_length=255, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        try:
            worker_name = self.worker.name if self.worker else "Deleted Worker"
        except Exception:
            worker_name = "Deleted Worker"
        return f"Gallery item for {worker_name}"

    class Meta:
        db_table = 'services_workergallery'

class Review(models.Model):
    worker = models.ForeignKey(Worker, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='worker_reviews')
    rating = models.IntegerField(choices=[(i, i) for i in range(1, 6)])
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        try:
            worker_name = self.worker.name if self.worker else "Deleted Worker"
        except Exception:
            worker_name = "Deleted Worker"
        return f"Review for {worker_name} by {self.user.email}"

    class Meta:
        db_table = 'services_review'


class WorkerVerification(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    worker = models.ForeignKey(Worker, on_delete=models.CASCADE, related_name='verifications')
    doc_type = models.CharField(max_length=100)
    document = models.FileField(upload_to='worker_verifications/')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    note = models.TextField(null=True, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        try:
            worker_name = self.worker.name if self.worker else "Deleted Worker"
        except Exception:
            worker_name = "Deleted Worker"
        return f"Verification {self.doc_type} for {worker_name}"

    class Meta:
        db_table = 'services_workerverification'
