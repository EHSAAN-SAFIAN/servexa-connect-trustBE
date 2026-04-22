from django.contrib import admin
from .models import Booking

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'worker', 'scheduled_at', 'status', 'total_price')
    list_filter = ('status', 'scheduled_at')
    search_fields = ('user__email', 'worker__name')
