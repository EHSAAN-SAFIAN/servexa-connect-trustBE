from rest_framework import generics, permissions, status
from rest_framework.response import Response
from .models import Booking
from .serializers import BookingSerializer
from drf_yasg.utils import swagger_auto_schema

class BookingCreateView(generics.CreateAPIView):
    queryset = Booking.objects.all()
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(tags=['Bookings'])
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)

    def perform_create(self, serializer):
        booking = serializer.save(user=self.request.user)
        # Notify provider in real-time
        try:
            from orders.websocket import notify_new_order
            notify_new_order(booking)
        except Exception as e:
            import logging
            logging.getLogger("bookings.views").error(f"Error triggering new order WebSocket notification: {e}")

class MyOrdersListView(generics.ListAPIView):
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(tags=['Bookings'])
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Booking.objects.none()
        return Booking.objects.filter(user=self.request.user).order_by('-scheduled_at')

class BookingDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(tags=['Bookings'])
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @swagger_auto_schema(tags=['Bookings'])
    def put(self, request, *args, **kwargs):
        return super().put(request, *args, **kwargs)

    @swagger_auto_schema(tags=['Bookings'])
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Booking.objects.none()
        return Booking.objects.filter(user=self.request.user)

    def perform_update(self, serializer):
        booking = serializer.save()
        # Notify client & provider in real-time
        try:
            from orders.websocket import notify_order_status_change
            event_type = "order_updated"
            if booking.status == "cancelled":
                event_type = "order_cancelled"
            notify_order_status_change(booking, event_type)
        except Exception as e:
            import logging
            logging.getLogger("bookings.views").error(f"Error triggering order update WebSocket notification: {e}")
