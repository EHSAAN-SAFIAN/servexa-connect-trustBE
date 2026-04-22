from rest_framework import serializers
from .models import Booking
from services.serializers import WorkerSerializer
from accounts.serializers import AddressSerializer

class BookingSerializer(serializers.ModelSerializer):
    worker_details = WorkerSerializer(source='worker', read_only=True)
    address_details = AddressSerializer(source='address', read_only=True)

    class Meta:
        model = Booking
        fields = '__all__'
        read_only_fields = ['user', 'status', 'total_price']

    def create(self, validated_data):
        # Logic to calculate total price or other defaults
        worker = validated_data['worker']
        validated_data['total_price'] = worker.hourly_rate # Simplified for now
        return super().create(validated_data)
