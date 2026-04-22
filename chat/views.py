from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Q
from .models import Message
from .serializers import MessageSerializer, ConversationSerializer
from bookings.models import Booking

class MessageListView(generics.ListAPIView):
    serializer_class = MessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        conversation_id = self.kwargs.get('conversation_id')
        # In this implementation, conversation_id is treated as the Booking ID
        return Message.objects.filter(booking_id=conversation_id).order_by('timestamp')

class SendMessageView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, conversation_id):
        booking = Booking.objects.get(id=conversation_id)
        content = request.data.get('text')
        
        if not content:
            return Response({"error": "Content required"}, status=status.HTTP_400_BAD_REQUEST)

        # Determine receiver
        receiver = booking.worker.user if request.user == booking.user else booking.user
        
        message = Message.objects.create(
            sender=request.user,
            receiver=receiver,
            booking=booking,
            content=content
        )
        
        serializer = MessageSerializer(message, context={'request': request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)

class ConversationListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        # Group by booking where user is either client or worker
        user_bookings = Booking.objects.filter(Q(user=request.user) | Q(worker__user=request.user))
        
        conversations = []
        for booking in user_bookings:
            last_msg = Message.objects.filter(booking=booking).order_by('-timestamp').first()
            if last_msg:
                other_party = booking.worker.user if request.user == booking.user else booking.user
                conversations.append({
                    "id": booking.id,
                    "other_party_name": other_party.name if hasattr(other_party, 'name') else other_party.email,
                    "last_message": last_msg.content,
                    "timestamp": last_msg.timestamp,
                    "unread_count": Message.objects.filter(booking=booking, receiver=request.user, is_read=False).count()
                })
        
        return Response(conversations)
