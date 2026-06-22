from django.contrib import admin
from .models import Payment, Payout

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('booking', 'amount', 'status', 'transaction_id', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('booking__id', 'transaction_id')

@admin.register(Payout)
class PayoutAdmin(admin.ModelAdmin):
    list_display = ('worker', 'amount', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('worker__name',)
