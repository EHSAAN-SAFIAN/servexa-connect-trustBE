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
    experience_years = serializers.SerializerMethodField()
    city = serializers.SerializerMethodField()
    country = serializers.SerializerMethodField()
    languages_spoken = serializers.SerializerMethodField()
    service_subcategory = serializers.SerializerMethodField()

    class Meta:
        model = Worker
        fields = [
            'id', 'category', 'category_name', 'mode', 'user', 'name', 'avatar', 'bio', 'skills',
            'hourly_rate', 'rating', 'trust_score', 'jobs_completed', 'is_verified', 'is_online',
            'created_at', 'updated_at', 'gallery', 'reviews',
            'experience_years', 'city', 'country', 'languages_spoken', 'service_subcategory',
        ]
        read_only_fields = ['user', 'rating', 'jobs_completed']

    def _get_provider_profile(self, obj):
        user = getattr(obj, 'user', None)
        if not user:
            return None
        try:
            return user.provider_profile
        except Exception:
            return None

    def get_experience_years(self, obj):
        profile = self._get_provider_profile(obj)
        return profile.experience_years if profile else None

    def get_city(self, obj):
        profile = self._get_provider_profile(obj)
        return profile.city if profile else None

    def get_country(self, obj):
        profile = self._get_provider_profile(obj)
        return profile.country if profile else None

    def get_languages_spoken(self, obj):
        profile = self._get_provider_profile(obj)
        return profile.languages_spoken if profile else None

    def get_service_subcategory(self, obj):
        profile = self._get_provider_profile(obj)
        return profile.service_subcategory if profile else None

    def to_representation(self, instance):
        data = super().to_representation(instance)
        profile = self._get_provider_profile(instance)
        if not profile:
            return data

        if not data.get('bio') and profile.bio:
            data['bio'] = profile.bio
        if not data.get('skills') and profile.skills:
            data['skills'] = profile.skills
        if not data.get('name') and profile.full_name:
            data['name'] = profile.full_name

        if not data.get('avatar') and profile.profile_image:
            request = self.context.get('request')
            url = profile.profile_image.url
            data['avatar'] = request.build_absolute_uri(url) if request else url

        return data
