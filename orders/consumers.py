import json
import logging
from urllib.parse import parse_qs
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.contrib.auth import get_user_model
from channels.db import database_sync_to_async

logger = logging.getLogger("orders.consumers")
User = get_user_model()

class OrderConsumer(AsyncJsonWebsocketConsumer):
    """
    WebSocket Consumer for Orders and Bookings events.
    Authenticates users using a query parameter JWT token (e.g. ?token=JWT_ACCESS_TOKEN)
    and places them into a private channel group named `user_<user_id>`.
    """
    async def connect(self):
        query_string = self.scope.get("query_string", b"").decode("utf-8")
        query_params = parse_qs(query_string)
        token = query_params.get("token", [None])[0]

        logger.debug(f"[WS Connect] Attempting connection. Token present: {token is not None}")

        if not token:
            logger.warning("[WS Connect] Connection rejected: Token query parameter is missing.")
            await self.close(code=4003)
            return

        self.user = await self.get_user(token)
        if not self.user or self.user.is_anonymous:
            logger.warning("[WS Connect] Connection rejected: Invalid or expired token.")
            await self.close(code=4003)
            return

        self.group_name = f"user_{self.user.id}"
        logger.info(f"[WS Connect] Connection accepted. User {self.user.id} ({self.user.email}) joined group {self.group_name}")

        # Join personal user group
        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )

        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, 'group_name'):
            logger.info(f"[WS Disconnect] User {self.user.id} disconnected. Leaving group {self.group_name} with code {close_code}")
            # Leave personal user group
            await self.channel_layer.group_discard(
                self.group_name,
                self.channel_name
            )

    @database_sync_to_async
    def get_user(self, token):
        try:
            from rest_framework_simplejwt.tokens import AccessToken
            access_token = AccessToken(token)
            user_id = access_token['user_id']
            return User.objects.get(id=user_id)
        except Exception as e:
            logger.error(f"[WS Auth] JWT Token authentication failed: {e}")
            return None

    async def receive_json(self, content, **kwargs):
        """
        Handle incoming JSON messages from client.
        Currently, clients only listen, but this handles client messages if needed.
        """
        logger.debug(f"[WS Receive] Message received from User {self.user.id}: {content}")
        await self.send_json({
            "type": "ack",
            "message": "Message received by server.",
            "echo": content
        })

    async def order_event(self, event):
        """
        Triggered when order events are broadcasted to the group.
        Sends the payload to the WebSocket client.
        """
        logger.info(f"[WS Send] Sending event to User {self.user.id}: {event}")
        payload = event.get("payload", {})
        await self.send_json(payload)
