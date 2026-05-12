from rest_framework import serializers
from .models import Message
from django.contrib.auth import get_user_model

User = get_user_model()

class MessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source='sender.name', read_only=True)
    is_me = serializers.SerializerMethodField()
    time = serializers.DateTimeField(source='timestamp', read_only=True)
    text = serializers.CharField(source='content')

    class Meta:
        model = Message
        fields = ['id', 'text', 'sender_name', 'is_me', 'time', 'is_read']

    def get_is_me(self, obj):
        request = self.context.get('request')
        if request:
            return obj.sender == request.user
        return False

class ConversationSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    other_party_name = serializers.CharField()
    last_message = serializers.CharField()
    timestamp = serializers.DateTimeField()
    unread_count = serializers.IntegerField()
