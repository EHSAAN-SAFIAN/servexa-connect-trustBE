from rest_framework import serializers
from .models import Category
from workers.models import Worker, WorkerGallery, Review
from django.contrib.auth import get_user_model

User = get_user_model()

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = '__all__'

class WorkerGallerySerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkerGallery
        fields = '__all__'

class ReviewSerializer(serializers.ModelSerializer):
    customer_name = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = ['id', 'worker', 'user', 'rating', 'comment', 'customer_name', 'created_at']
        read_only_fields = ['user']

    def get_customer_name(self, obj):
        if hasattr(obj.user, 'name') and obj.user.name:
            return obj.user.name
        return obj.user.email

class WorkerSerializer(serializers.ModelSerializer):
    category_name = serializers.ReadOnlyField(source='category.name')
    gallery = WorkerGallerySerializer(many=True, read_only=True)
    reviews = ReviewSerializer(many=True, read_only=True)

    class Meta:
        model = Worker
        fields = '__all__'
        read_only_fields = ['user', 'rating', 'jobs_completed']
