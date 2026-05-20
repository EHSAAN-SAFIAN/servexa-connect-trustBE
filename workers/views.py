from datetime import timedelta

from django.db.models import Sum
from django.db.models.functions import TruncDate
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from bookings.models import Booking
from payments.models import Payment, Payout
from .models import Worker, Review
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
)


def _get_my_worker(request) -> Worker:
    worker = Worker.objects.filter(user=request.user).first()
    if not worker:
        # Keep error shape consistent across endpoints
        raise NotFound("Worker profile not found for this user.")
    return worker


class WorkerProfileView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        worker = _get_my_worker(request)
        return Response(WorkerProfileSerializer(worker, context={"request": request}).data)

    def put(self, request):
        worker = _get_my_worker(request)
        serializer = WorkerProfileSerializer(worker, data=request.data, partial=False, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class WorkerAvailabilityView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request):
        worker = _get_my_worker(request)
        serializer = WorkerAvailabilitySerializer(worker, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class WorkerAvatarUploadView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        worker = _get_my_worker(request)
        serializer = WorkerAvatarUploadSerializer(worker, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)


class WorkerOrdersListView(generics.ListAPIView):
    serializer_class = WorkerOrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        worker = _get_my_worker(self.request)
        qs = Booking.objects.filter(worker=worker).order_by("-created_at")
        status_q = self.request.query_params.get("status")
        if status_q:
            qs = qs.filter(status=status_q)
        return qs


class WorkerOrderAcceptRejectView(APIView):
    permission_classes = [permissions.IsAuthenticated]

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

        return Response(WorkerOrderSerializer(booking, context={"request": request}).data)


class WorkerOrderUpdateStageView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    _FLOW = ["on_the_way", "arrived", "working", "completed"]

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

        return Response(WorkerOrderSerializer(booking, context={"request": request}).data)


class WorkerEarningsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        worker = _get_my_worker(request)

        completed_amount = (
            Payment.objects.filter(booking__worker=worker, status="completed").aggregate(s=Sum("amount")).get("s") or 0
        )
        pending_amount = (
            Payment.objects.filter(booking__worker=worker, status="pending").aggregate(s=Sum("amount")).get("s") or 0
        )
        payout_pending = (
            Payout.objects.filter(worker=worker, status="pending").aggregate(s=Sum("amount")).get("s") or 0
        )
        available = completed_amount - payout_pending
        payload = {
            "total_earned": completed_amount,
            "pending_payments": pending_amount,
            "available_balance": available if available > 0 else 0,
        }
        return Response(WorkerEarningsSerializer(payload).data)


class WorkerStatisticsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        worker = _get_my_worker(request)

        # 30 day window for "monthly"
        since = timezone.now().date() - timedelta(days=30)
        
        # Monthly earnings
        monthly_earnings = Payment.objects.filter(
            booking__worker=worker, 
            status="completed", 
            created_at__date__gte=since
        ).aggregate(s=Sum("amount")).get("s") or 0
        
        # Total earnings
        total_earnings = Payment.objects.filter(
            booking__worker=worker, 
            status="completed"
        ).aggregate(s=Sum("amount")).get("s") or 0

        # Daily chart data
        daily = (
            Payment.objects.filter(booking__worker=worker, status="completed", created_at__date__gte=since)
            .annotate(day=TruncDate("created_at"))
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

    def perform_create(self, serializer):
        worker = _get_my_worker(self.request)
        serializer.save(worker=worker)


class WorkerVerificationCreateView(generics.CreateAPIView):
    serializer_class = WorkerVerificationCreateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        worker = _get_my_worker(self.request)
        serializer.save(worker=worker)


class WorkerReviewsListView(generics.ListAPIView):
    serializer_class = WorkerReviewSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        worker = _get_my_worker(self.request)
        return Review.objects.filter(worker=worker).order_by("-created_at")


class WorkerChatSendView(APIView):
    permission_classes = [permissions.IsAuthenticated]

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
