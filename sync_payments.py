import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'trainLikeBalleBE.settings')
django.setup()

from bookings.models import Booking
from payments.models import Payment
from django.db.models import Sum

def sync_payments():
    print("Syncing payments for completed bookings...")
    completed_bookings = Booking.objects.filter(status='completed')
    count = 0
    for booking in completed_bookings:
        payment, created = Payment.objects.get_or_create(
            booking=booking,
            defaults={
                'amount': booking.total_price,
                'status': 'completed'
            }
        )
        if created:
            count += 1
        elif payment.status != 'completed':
            payment.status = 'completed'
            payment.save()
            count += 1
    
    print(f"Fixed {count} payment records.")

if __name__ == "__main__":
    sync_payments()
