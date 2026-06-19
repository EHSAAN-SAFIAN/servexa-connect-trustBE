from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.validators import RegexValidator
from django.db import models

phone_validator = RegexValidator(
    regex=r'^\+?[0-9]{10,15}$',
    message='Enter a valid phone number.',
)

class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra):
        if not email:
            raise ValueError('Email is required')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault('is_staff', True)
        extra.setdefault('is_superuser', True)
        return self.create_user(email, password, **extra)

class User(AbstractBaseUser, PermissionsMixin):
    name        = models.CharField(max_length=150, default='', blank=True)
    email       = models.EmailField(unique=True)
    phone       = models.CharField(max_length=16, null=True, blank=True, validators=[phone_validator])

    is_active   = models.BooleanField(default=True)
    is_staff    = models.BooleanField(default=False)
    mode        = models.CharField(max_length=20, default='client')
    is_onboarded = models.BooleanField(default=False)
    date_joined = models.DateTimeField(auto_now_add=True)

    # Fields for Forgot Password
    reset_otp          = models.CharField(max_length=6, blank=True)
    reset_otp_created  = models.DateTimeField(null=True, blank=True)

    objects = UserManager()
    USERNAME_FIELD  = 'email'
    REQUIRED_FIELDS = ['name']

    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'

    def __str__(self):
        return self.email

class Address(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='addresses')
    label = models.CharField(max_length=50, help_text="e.g. Home, Office")
    address_line = models.TextField()
    city = models.CharField(max_length=100)
    zip_code = models.CharField(max_length=20)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.label} - {self.user.email}"

class Favorite(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='favorites')
    worker = models.ForeignKey('workers.Worker', on_delete=models.CASCADE, related_name='favorited_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'worker')

    def __str__(self):
        try:
            worker_name = self.worker.name if self.worker else "Deleted Worker"
        except Exception:
            worker_name = "Deleted Worker"
        return f"{self.user.email} likes {worker_name}"
