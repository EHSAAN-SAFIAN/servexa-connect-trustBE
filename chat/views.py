from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Q
from django.shortcuts import get_object_or_404
from .models import Message
from .serializers import MessageSerializer, ConversationSerializer
from bookings.models import Booking
from ably.sync import AblyRestSync as AblyRest
from django.conf import settings
from decouple import config

class MessageListView(generics.ListAPIView):
    serializer_class = MessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        conversation_id = self.kwargs.get('conversation_id')
        booking = get_object_or_404(Booking, id=conversation_id)
        
        # Check if user is either the client or the worker
        if self.request.user != booking.user and self.request.user != booking.worker.user:
            return Message.objects.none()

        return Message.objects.filter(booking_id=conversation_id).order_by('timestamp')

class SendMessageView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, conversation_id):
        booking = get_object_or_404(Booking, id=conversation_id)
        if not getattr(booking.worker, "user", None):
            return Response(
                {"error": "This booking's worker is not linked to a user account yet."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if request.user != booking.user and request.user != booking.worker.user:
            return Response(
                {"error": "You do not have permission to send messages for this conversation."},
                status=status.HTTP_403_FORBIDDEN,
            )

        content = request.data.get('text')
        if not content:
            return Response({"error": "Content required"}, status=status.HTTP_400_BAD_REQUEST)

        receiver = booking.worker.user if request.user == booking.user else booking.user

        message = Message.objects.create(
            sender=request.user,
            receiver=receiver,
            booking=booking,
            content=content,
        )

        serializer = MessageSerializer(message, context={'request': request})
        data = serializer.data

        # Publish to Ably
        try:
            api_key = config('ABLY_API_KEY', default='').strip().strip('"').strip("'")
            if api_key:
                print(f"Publishing to Ably with key: {api_key[:5]}...{api_key[-5:]}")
                ably = AblyRest(api_key)
                channel_name = f'chat:{conversation_id}'
                channel = ably.channels.get(channel_name)
                # We publish the message data
                publish_response = channel.publish(name='message', data=data, client_id=str(request.user.id))
                print(f"Successfully published to Ably channel: {channel_name}. Response: {publish_response}")
            else:
                print("CRITICAL: ABLY_API_KEY is empty or not found!")
        except Exception as e:
            print(f"Ably publish error: {e}")
            import traceback
            traceback.print_exc()

        return Response(data, status=status.HTTP_201_CREATED)

class ConversationListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        # Group by booking where user is either client or worker
        user_bookings = Booking.objects.filter(Q(user=request.user) | Q(worker__user=request.user))
        
        conversations = []
        for booking in user_bookings:
            last_msg = Message.objects.filter(booking=booking).order_by('-timestamp').first()
            
            # Identify other party correctly
            if request.user == booking.user:
                # I am the client, other party is the worker
                other_party = booking.worker.user
            else:
                # I am the worker, other party is the client
                other_party = booking.user
            
            if not other_party:
                continue

            conversations.append({
                "id": booking.id,
                "other_party_name": other_party.name if hasattr(other_party, 'name') else other_party.email,
                "other_party_id": other_party.id,
                "worker_id": booking.worker.id,
                "last_message": last_msg.content if last_msg else "Start a conversation...",
                "timestamp": last_msg.timestamp if last_msg else booking.created_at,
                "unread_count": Message.objects.filter(booking=booking, receiver=request.user, is_read=False).count()
            })
        
        return Response(conversations)
class MarkAsReadView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, conversation_id):
        # Mark all unread messages received by this user in this conversation as read
        messages = Message.objects.filter(
            booking_id=conversation_id,
            receiver=request.user,
            is_read=False
        )
        
        count = messages.count()
        if count > 0:
            messages.update(is_read=True)
            
            # Notify the other party that their messages have been read
            try:
                api_key = config('ABLY_API_KEY', default='').strip().strip('"').strip("'")
                if api_key:
                    ably = AblyRest(api_key)
                    channel = ably.channels.get(f'chat:{conversation_id}')
                    channel.publish('read', {'reader_id': request.user.id})
            except Exception as e:
                print(f"Ably publish read error: {e}")
                
        return Response({"status": "success", "marked_read": count})

class AblyAuthView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        try:
            api_key = config('ABLY_API_KEY', default='').strip().strip('"').strip("'")
            client = AblyRest(api_key)
            
            # Create a token request for the current user
            token_params = {
                'clientId': str(request.user.id),
                'capability': '{"*":["*"]}' 
            }
            
            token_request = client.auth.create_token_request(token_params)
            
            # Format response to match the frontend expectation
            return Response({
                "success": True,
                "result": token_request.to_dict()
            })
        except Exception as e:
            return Response({
                "success": False,
                "error": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
