import logging
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

logger = logging.getLogger("orders.websocket")

def send_ws_event(user_id: int, event_type: str, payload: dict):
    """
    Sends a WebSocket event to the user's specific group channel `user_<user_id>`.
    """
    channel_layer = get_channel_layer()
    if channel_layer is None:
        logger.warning(f"Channel layer is not configured. Could not send {event_type} to user {user_id}")
        return

    group_name = f"user_{user_id}"
    message = {
        "type": "order_event",
        "payload": {
            "type": event_type,
            **payload
        }
    }
    
    logger.info(f"Broadcasting event {event_type} to group {group_name}: {payload}")
    try:
        async_to_sync(channel_layer.group_send)(group_name, message)
    except Exception as e:
        logger.error(f"Failed to send event {event_type} to user {user_id} via channel layer: {e}")

def notify_new_order(booking):
    """
    Notify the provider of a newly created booking.
    """
    try:
        worker_user = booking.worker.user
        if not worker_user:
            logger.warning(f"Booking {booking.id} has a worker with no associated user.")
            return

        # Prepare payload matching WorkerOrderSerializer / expected format
        from workers.serializers import WorkerOrderSerializer
        # We need a context-free serialization
        data = WorkerOrderSerializer(booking).data

        payload = {
            "booking_id": booking.id,
            "order": data
        }
        send_ws_event(worker_user.id, "new_order", payload)
    except Exception as e:
        logger.error(f"Error notifying new order: {e}", exc_info=True)

def notify_order_status_change(booking, event_type: str):
    """
    Notify both the client and provider of order status/stage changes.
    event_type can be: order_accepted, order_rejected, order_completed, order_cancelled, order_updated.
    """
    try:
        from workers.serializers import WorkerOrderSerializer
        from bookings.serializers import BookingSerializer

        # Serialize order details
        worker_order_data = WorkerOrderSerializer(booking).data
        client_booking_data = BookingSerializer(booking).data

        # Notify client
        if booking.user:
            client_payload = {
                "booking_id": booking.id,
                "status": booking.status,
                "stage": booking.stage,
                "order": client_booking_data
            }
            send_ws_event(booking.user.id, event_type, client_payload)

        # Notify provider
        if booking.worker and booking.worker.user:
            provider_payload = {
                "booking_id": booking.id,
                "status": booking.status,
                "stage": booking.stage,
                "order": worker_order_data
            }
            send_ws_event(booking.worker.user.id, event_type, provider_payload)

    except Exception as e:
        logger.error(f"Error notifying order status change: {e}", exc_info=True)
