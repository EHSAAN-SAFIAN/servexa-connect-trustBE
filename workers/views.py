from datetime import timedelta

from django.db.models import Sum
from django.db.models.functions import TruncDate
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_yasg.utils import swagger_auto_schema

from bookings.models import Booking
from payments.models import Payment, Payout
from services.models import Category
from .models import Worker, Review, ProviderProfile
from chat.models import Message

from .serializers import (
    WorkerProfileSerializer,
    WorkerAvailabilitySerializer,
    WorkerAvatarUploadSerializer,
    WorkerOrderSerializer,
    WorkerAcceptRejectSerializer,
    WorkerUpdateStageSerializer,
    WorkerEarningsSerializer,
    WorkerStatisticsSerializer,
    PayoutCreateSerializer,
    WorkerVerificationCreateSerializer,
    WorkerReviewSerializer,
    WorkerChatSendSerializer,
    MessageOutSerializer,
    ProviderProfileSerializer,
)


def _get_my_worker(request) -> Worker:
    worker = Worker.objects.filter(user=request.user).first()
    if worker:
        return worker

    try:
        provider_profile = ProviderProfile.objects.get(user=request.user)
    except ProviderProfile.DoesNotExist:
        raise NotFound("Worker profile not found for this user.")

    category = None
    if provider_profile.service_category:
        category = Category.objects.filter(name__iexact=provider_profile.service_category).first()
        if not category:
            category = Category.objects.create(name=provider_profile.service_category)

    worker = Worker.objects.create(
        user=request.user,
        category=category,
        name=provider_profile.full_name,
        bio=provider_profile.bio or "",
        skills=provider_profile.skills or "",
        hourly_rate=0.00,
        is_verified=provider_profile.is_verified,
        is_online=False,
    )
    return worker


class WorkerProfileView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(tags=['Workers'])
    def get(self, request):
        worker = _get_my_worker(request)
        return Response(WorkerProfileSerializer(worker, context={"request": request}).data)

    @swagger_auto_schema(tags=['Workers'])
    def put(self, request):
        worker = _get_my_worker(request)
        serializer = WorkerProfileSerializer(worker, data=request.data, partial=False, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class WorkerAvailabilityView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(tags=['Workers'])
    def patch(self, request):
        worker = _get_my_worker(request)
        serializer = WorkerAvailabilitySerializer(worker, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class WorkerAvatarUploadView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(tags=['Workers'])
    def post(self, request):
        worker = _get_my_worker(request)
        serializer = WorkerAvatarUploadSerializer(worker, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)


class WorkerOrdersListView(generics.ListAPIView):
    serializer_class = WorkerOrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(tags=['Bookings'])
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        worker = _get_my_worker(self.request)
        qs = Booking.objects.filter(worker=worker).order_by("-created_at")
        status_q = self.request.query_params.get("status")
        if status_q:
            qs = qs.filter(status=status_q)
        return qs


class WorkerOrderAcceptRejectView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(tags=['Bookings'])
    def patch(self, request, id: int):
        worker = _get_my_worker(request)
        booking = get_object_or_404(Booking, id=id, worker=worker)

        serializer = WorkerAcceptRejectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        action = serializer.validated_data["action"]

        if booking.status not in {"pending", "accepted"}:
            return Response(
                {"error": f"Cannot {action} a booking in status '{booking.status}'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if action == "accept":
            booking.status = "accepted"
            if booking.stage == "requested":
                booking.stage = "on_the_way"
        else:
            booking.status = "cancelled"
        booking.save(update_fields=["status", "stage", "updated_at"])

        # Trigger WebSocket event
        try:
            from orders.websocket import notify_order_status_change
            event_type = "order_accepted" if action == "accept" else "order_rejected"
            notify_order_status_change(booking, event_type)
        except Exception as e:
            import logging
            logging.getLogger("workers.views").error(f"Error triggering WebSocket notification on accept/reject: {e}")

        return Response(WorkerOrderSerializer(booking, context={"request": request}).data)


class WorkerOrderUpdateStageView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    _FLOW = ["on_the_way", "arrived", "working", "completed"]

    @swagger_auto_schema(tags=['Bookings'])
    def post(self, request, id: int):
        worker = _get_my_worker(request)
        booking = get_object_or_404(Booking, id=id, worker=worker)

        serializer = WorkerUpdateStageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        next_stage = serializer.validated_data["stage"]

        if booking.status in {"cancelled"}:
            return Response({"error": "Cannot update a cancelled booking."}, status=status.HTTP_400_BAD_REQUEST)

        # Enforce stage order
        current = booking.stage
        if current == "requested":
            current_index = -1
        else:
            current_index = self._FLOW.index(current) if current in self._FLOW else -1
        next_index = self._FLOW.index(next_stage)

        if next_index < current_index:
            return Response({"error": "Cannot move stage backwards."}, status=status.HTTP_400_BAD_REQUEST)

        booking.stage = next_stage
        if next_stage in {"on_the_way", "arrived", "working"}:
            booking.status = "in_progress" if booking.status != "accepted" else "accepted"
        if next_stage == "completed":
            booking.status = "completed"
            # Update payment status to completed when job is done
            try:
                payment = Payment.objects.get(booking=booking)
                payment.status = 'completed'
                payment.save(update_fields=['status', 'updated_at'])
            except Payment.DoesNotExist:
                # If for some reason payment doesn't exist, create it as completed
                Payment.objects.create(
                    booking=booking,
                    amount=booking.total_price,
                    status='completed'
                )
        booking.save(update_fields=["stage", "status", "updated_at"])

        # Trigger WebSocket event
        try:
            from orders.websocket import notify_order_status_change
            event_type = "order_completed" if next_stage == "completed" else "order_updated"
            notify_order_status_change(booking, event_type)
        except Exception as e:
            import logging
            logging.getLogger("workers.views").error(f"Error triggering WebSocket notification on stage update: {e}")

        return Response(WorkerOrderSerializer(booking, context={"request": request}).data)


class WorkerEarningsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(tags=['Payments'])
    def get(self, request):
        worker = _get_my_worker(request)

        completed_amount = (
            Payment.objects.filter(booking__worker=worker, status__iexact="completed").aggregate(s=Sum("amount")).get("s") or 0
        )
        pending_amount = (
            Payment.objects.filter(booking__worker=worker, status__iexact="pending").aggregate(s=Sum("amount")).get("s") or 0
        )
        payout_pending = (
            Payout.objects.filter(worker=worker, status__iexact="pending").aggregate(s=Sum("amount")).get("s") or 0
        )
        available = completed_amount - payout_pending
        payload = {
            "total_earned": completed_amount,
            "total_earnings": completed_amount,
            "pending_payments": pending_amount,
            "available_balance": available if available > 0 else 0,
        }
        return Response(WorkerEarningsSerializer(payload).data)


class WorkerStatisticsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(tags=['Workers'])
    def get(self, request):
        worker = _get_my_worker(request)

        # 30 day window for "monthly"
        since = timezone.now().date() - timedelta(days=30)
        
        # Monthly earnings
        monthly_earnings = Payment.objects.filter(
            booking__worker=worker,
            status__iexact="completed",
            updated_at__date__gte=since,
        ).aggregate(s=Sum("amount")).get("s") or 0
        
        # Total earnings
        total_earnings = Payment.objects.filter(
            booking__worker=worker,
            status__iexact="completed",
        ).aggregate(s=Sum("amount")).get("s") or 0

        # Daily chart data
        daily = (
            Payment.objects.filter(
                booking__worker=worker,
                status__iexact="completed",
                updated_at__date__gte=since,
            )
            .annotate(day=TruncDate("updated_at"))
            .values("day")
            .annotate(amount=Sum("amount"))
            .order_by("day")
        )
        daily_payload = [{"date": d["day"].isoformat(), "amount": str(d["amount"])} for d in daily]

        # Jobs counts
        jobs_completed = Booking.objects.filter(worker=worker, status="completed").count()
        
        # Rating
        avg_rating = Review.objects.filter(worker=worker).aggregate(s=Sum("rating")).get("s") or 0
        reviews_count = Review.objects.filter(worker=worker).count()
        average_rating = (avg_rating / reviews_count) if reviews_count else 0

        payload = {
            "monthly_earnings": monthly_earnings,
            "jobs_done": jobs_completed,
            "rating": round(average_rating, 2),
            "trust_score": worker.trust_score,
            "total_earnings": total_earnings,
            "jobs_completed": jobs_completed,
            "daily_revenue": daily_payload,
        }
        serializer = WorkerStatisticsSerializer(payload)

        return Response(serializer.data)

class WorkerPayoutsCreateView(generics.CreateAPIView):
    serializer_class = PayoutCreateSerializer
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(tags=['Payments'])
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)

    def perform_create(self, serializer):
        worker = _get_my_worker(self.request)
        serializer.save(worker=worker)


class WorkerVerificationCreateView(generics.CreateAPIView):
    serializer_class = WorkerVerificationCreateSerializer
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(tags=['Admin'])
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)

    def perform_create(self, serializer):
        worker = _get_my_worker(self.request)
        serializer.save(worker=worker)


class WorkerReviewsListView(generics.ListAPIView):
    serializer_class = WorkerReviewSerializer
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(tags=['Workers'])
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        worker = _get_my_worker(self.request)
        return Review.objects.filter(worker=worker).order_by("-created_at")


class WorkerChatSendView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(tags=['Workers'])
    def post(self, request):
        worker = _get_my_worker(request)
        serializer = WorkerChatSendSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        booking = get_object_or_404(Booking, id=serializer.validated_data["booking_id"], worker=worker)
        receiver = booking.user

        message = Message.objects.create(
            sender=request.user,
            receiver=receiver,
            booking=booking,
            content=serializer.validated_data.get("text", "") or "",
            image=serializer.validated_data.get("image"),
        )
        return Response(MessageOutSerializer(message, context={"request": request}).data, status=status.HTTP_201_CREATED)


def sync_worker_from_provider_profile(profile, user=None):
    """Mirror completed onboarding data onto the public Worker record."""
    from services.models import Category

    user = user or profile.user
    category_obj = Category.objects.filter(name__iexact=profile.service_category).first()
    if not category_obj and profile.service_category:
        category_obj = Category.objects.create(name=profile.service_category)

    worker_defaults = {
        'category': category_obj,
        'name': profile.full_name,
        'bio': profile.bio,
        'skills': profile.skills,
        'hourly_rate': 45.00,
        'is_verified': True,
        'is_online': True,
        'trust_score': 85,
    }
    if profile.profile_image:
        worker_defaults['avatar'] = profile.profile_image

    worker, created = Worker.objects.get_or_create(user=user, defaults=worker_defaults)
    if not created:
        worker.name = profile.full_name
        worker.bio = profile.bio
        worker.skills = profile.skills
        if category_obj:
            worker.category = category_obj
        if profile.profile_image:
            worker.avatar = profile.profile_image
        if not worker.hourly_rate or worker.hourly_rate <= 0:
            worker.hourly_rate = 45.00
        worker.is_verified = True
        if worker.trust_score <= 0:
            worker.trust_score = 85
        worker.save()

    if user.name != profile.full_name:
        user.name = profile.full_name
    if profile.phone and user.phone != profile.phone:
        user.phone = profile.phone
    user.is_onboarded = True
    if user.mode != 'provider':
        user.mode = 'provider'
    user.save(update_fields=['name', 'phone', 'is_onboarded', 'mode'])

    return worker


class ProviderOnboardingView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def _sanitize_payload(self, data):
        clean_data = {}
        for key, value in data.items():
            if value is None:
                continue
            if isinstance(value, str) and value.strip() == "":
                continue
            if isinstance(value, (list, tuple)) and all(
                (item is None or (isinstance(item, str) and item.strip() == "")) for item in value
            ):
                continue
            clean_data[key] = value
        return clean_data

    @swagger_auto_schema(tags=['Workers'])
    def get(self, request):
        try:
            profile = ProviderProfile.objects.get(user=request.user)
        except ProviderProfile.DoesNotExist:
            return Response({"detail": "No provider profile found."}, status=status.HTTP_404_NOT_FOUND)

        if profile.onboarding_completed:
            sync_worker_from_provider_profile(profile, request.user)

        serializer = ProviderProfileSerializer(profile)
        return Response(serializer.data)

    @swagger_auto_schema(tags=['Workers'])
    def post(self, request):
        # Create profile (Draft or initial setup)
        if ProviderProfile.objects.filter(user=request.user).exists():
            return Response({"detail": "Provider profile already exists."}, status=status.HTTP_400_BAD_REQUEST)

        data = self._sanitize_payload(request.data.copy())
        serializer = ProviderProfileSerializer(data=data, partial=True)
        if serializer.is_valid():
            serializer.save(user=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(tags=['Workers'])
    def put(self, request):
        # Update existing profile draft or create it if missing via serializer
        try:
            profile = ProviderProfile.objects.get(user=request.user)
            created = False
        except ProviderProfile.DoesNotExist:
            profile = ProviderProfile(user=request.user)
            created = True

        data = self._sanitize_payload(request.data.copy())
        serializer = ProviderProfileSerializer(profile, data=data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(tags=['Workers'])
    def patch(self, request):
        try:
            profile = ProviderProfile.objects.get(user=request.user)
        except ProviderProfile.DoesNotExist:
            return Response({"detail": "Provider profile not found."}, status=status.HTTP_404_NOT_FOUND)

        data = self._sanitize_payload(request.data.copy())
        serializer = ProviderProfileSerializer(profile, data=data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ProviderOnboardingCompleteView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(tags=['Workers'])
    def post(self, request):
        try:
            profile = ProviderProfile.objects.get(user=request.user)
        except ProviderProfile.DoesNotExist:
            return Response({"detail": "Profile not found."}, status=status.HTTP_404_NOT_FOUND)
        
        # Verify the minimum required fields before marking onboarding complete
        required_fields = [
            'full_name', 'phone', 'cnic_number', 'service_category', 
            'bio', 'city', 'address',
            'cnic_front', 'cnic_back', 'selfie_image', 'bank_name', 
            'account_title', 'account_number'
        ]
        
        missing = []
        for field in required_fields:
            if not getattr(profile, field):
                missing.append(field)

        if not profile.working_days:
            missing.append('working_days')

        if missing:
            return Response({
                "detail": "Cannot complete onboarding. Some required fields are missing.",
                "missing_fields": missing
            }, status=status.HTTP_400_BAD_REQUEST)

        profile.onboarding_completed = True
        profile.save()

        sync_worker_from_provider_profile(profile, request.user)

        return Response({
            "success": True,
            "onboarding_completed": True
        })


class RoleSwitchView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(tags=['Authentication'])
    def post(self, request):
        target_role = request.data.get("role")
        if target_role not in ["client", "provider"]:
            return Response({"detail": "Invalid role specified."}, status=status.HTTP_400_BAD_REQUEST)

        response_data = {
            "role": target_role,
            "provider_profile_exists": False,
            "onboarding_completed": False
        }

        try:
            profile = ProviderProfile.objects.get(user=request.user)
            response_data["provider_profile_exists"] = True
            response_data["onboarding_completed"] = profile.onboarding_completed
        except ProviderProfile.DoesNotExist:
            pass

        return Response(response_data)

