from django.db import models
from rest_framework import generics, permissions, filters
from rest_framework.response import Response
from .models import Category
from workers.models import Worker, Review
from .serializers import CategorySerializer, WorkerSerializer, ReviewSerializer
from rest_framework import serializers

class CategoryListView(generics.ListAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    authentication_classes = []
    permission_classes = [permissions.AllowAny]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'description']
    ordering_fields = ['name', 'created_at']

class WorkerListView(generics.ListAPIView):
    serializer_class = WorkerSerializer
    authentication_classes = []
    permission_classes = [permissions.AllowAny]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'bio', 'category__name']
    ordering_fields = ['rating', 'hourly_rate', 'jobs_completed', 'created_at']

    def get_queryset(self):
        queryset = Worker.objects.all()
        category_id = self.request.query_params.get('category')
        if category_id:
            queryset = queryset.filter(category_id=category_id)
        return queryset

class WorkerDetailView(generics.RetrieveAPIView):
    queryset = Worker.objects.all()
    serializer_class = WorkerSerializer
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

class WorkerCreateUpdateView(generics.CreateAPIView, generics.UpdateAPIView):
    queryset = Worker.objects.all()
    serializer_class = WorkerSerializer
    authentication_classes = []
    permission_classes = [permissions.AllowAny] # In production, this should be IsAuthenticated

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def perform_update(self, serializer):
        serializer.save(user=self.request.user)

class ServiceSearchView(generics.GenericAPIView):
    """
    Unified search for Categories and Workers.
    """
    authentication_classes = []
    permission_classes = [permissions.AllowAny]
    serializer_class = serializers.Serializer

    def get(self, request, *args, **kwargs):
        query = request.query_params.get('q', '')
        if not query:
            return Response({"categories": [], "workers": []})

        categories = Category.objects.filter(
            models.Q(name__icontains=query) | 
            models.Q(description__icontains=query)
        ).distinct()
        
        workers = Worker.objects.filter(
            models.Q(name__icontains=query) | 
            models.Q(bio__icontains=query) |
            models.Q(category__name__icontains=query)
        ).distinct()

        return Response({
            "categories": CategorySerializer(categories[:5], many=True, context={'request': request}).data,
            "workers": WorkerSerializer(workers[:10], many=True, context={'request': request}).data
        })

class ReviewCreateView(generics.CreateAPIView):
    queryset = Review.objects.all()
    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class ReviewListView(generics.ListAPIView):
    serializer_class = ReviewSerializer
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        worker_id = self.kwargs.get('worker_id')
        return Review.objects.filter(worker_id=worker_id).order_by('-created_at')
