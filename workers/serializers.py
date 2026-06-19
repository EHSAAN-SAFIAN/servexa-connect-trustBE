from rest_framework import serializers

from bookings.models import Booking
from accounts.serializers import AddressSerializer
from .models import Worker, Review, WorkerVerification, ProviderProfile
from payments.models import Payout, Payment
from chat.models import Message


class WorkerProfileSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source='user.email', read_only=True)
    phone = serializers.CharField(source='user.phone', read_only=True)

    class Meta:
        model = Worker
        fields = [
            "id",
            "user",
            "email",
            "phone",
            "category",
            "name",
            "avatar",
            "bio",
            "skills",
            "hourly_rate",
            "rating",
            "mode",
            "trust_score",
            "jobs_completed",
            "is_verified",
            "is_online",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "user",
            "rating",
            "trust_score",
            "jobs_completed",
            "is_verified",
            "created_at",
            "updated_at",
        ]


class WorkerAvailabilitySerializer(serializers.ModelSerializer):
    class Meta:
        model = Worker
        fields = ["is_online"]


class WorkerAvatarUploadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Worker
        fields = ["avatar"]


class WorkerOrderSerializer(serializers.ModelSerializer):
    customer_email = serializers.ReadOnlyField(source="user.email")
    customer_name = serializers.SerializerMethodField()
    address_details = AddressSerializer(source="address", read_only=True)

    class Meta:
        model = Booking
        fields = [
            "id",
            "customer_email",
            "customer_name",
            "worker",
            "address",
            "address_details",
            "scheduled_at",
            "status",
            "stage",
            "total_price",
            "notes",
            "created_at",
            "updated_at",
        ]

    def get_customer_name(self, obj):
        if hasattr(obj.user, "name") and obj.user.name:
            return obj.user.name
        return obj.user.email


class WorkerAcceptRejectSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=["accept", "reject"])


class WorkerUpdateStageSerializer(serializers.Serializer):
    stage = serializers.ChoiceField(choices=["on_the_way", "arrived", "working", "completed"])


class WorkerEarningsSerializer(serializers.Serializer):
    total_earned = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_earnings = serializers.DecimalField(max_digits=12, decimal_places=2)
    pending_payments = serializers.DecimalField(max_digits=12, decimal_places=2)
    available_balance = serializers.DecimalField(max_digits=12, decimal_places=2)


class WorkerStatisticsSerializer(serializers.Serializer):
    monthly_earnings = serializers.DecimalField(max_digits=12, decimal_places=2)
    jobs_done = serializers.IntegerField()
    rating = serializers.DecimalField(max_digits=3, decimal_places=2)
    trust_score = serializers.IntegerField()
    total_earnings = serializers.DecimalField(max_digits=12, decimal_places=2)
    jobs_completed = serializers.IntegerField()
    # Minimal “chart” payload: list of {date, amount}
    daily_revenue = serializers.ListField(child=serializers.DictField(), allow_empty=True)


class PayoutCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payout
        fields = ["id", "amount", "bank_account", "status", "created_at"]
        read_only_fields = ["id", "status", "created_at"]


class WorkerVerificationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkerVerification
        fields = ["id", "doc_type", "document", "status", "note", "uploaded_at"]
        read_only_fields = ["id", "status", "note", "uploaded_at"]


class WorkerReviewSerializer(serializers.ModelSerializer):
    customer_name = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = ["id", "rating", "comment", "customer_name", "created_at"]

    def get_customer_name(self, obj):
        if hasattr(obj.user, "name") and obj.user.name:
            return obj.user.name
        return obj.user.email


class WorkerChatSendSerializer(serializers.Serializer):
    booking_id = serializers.IntegerField()
    text = serializers.CharField(required=False, allow_blank=False)
    image = serializers.ImageField(required=False)

    def validate(self, attrs):
        text = attrs.get("text")
        image = attrs.get("image")
        if not text and not image:
            raise serializers.ValidationError("Either 'text' or 'image' is required.")
        return attrs


class MessageOutSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ["id", "sender", "receiver", "booking", "content", "image", "is_read", "timestamp"]


class ProviderProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProviderProfile
        fields = '__all__'
        read_only_fields = ('user', 'is_verified', 'onboarding_completed')

    def validate_phone(self, value):
        if not value or len(value) < 9 or len(value) > 13:
            raise serializers.ValidationError("Please provide a valid phone number.")
        return value

    def validate_bio(self, value):
        if len(value) < 10:
            raise serializers.ValidationError("Bio must be at least 10 characters long.")
        return value

    def validate_cnic_number(self, value):
        import re

        pattern = r'^\d{5}-\d{7}-\d{1}$'

        if not re.match(pattern, value):
            raise serializers.ValidationError(
                "CNIC must be in format 12345-1234567-1"
            )
        return value

