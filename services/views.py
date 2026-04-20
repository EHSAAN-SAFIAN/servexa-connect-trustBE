from rest_framework import generics, permissions
from .models import Category, Worker
from .serializers import CategorySerializer, WorkerSerializer

class CategoryListView(generics.ListAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [permissions.AllowAny]

class WorkerListView(generics.ListAPIView):
    serializer_class = WorkerSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        queryset = Worker.objects.all()
        category_id = self.request.query_params.get('category')
        if category_id:
            queryset = queryset.filter(category_id=category_id)
        return queryset

class WorkerDetailView(generics.RetrieveAPIView):
    queryset = Worker.objects.all()
    serializer_class = WorkerSerializer
    permission_classes = [permissions.AllowAny]

class WorkerCreateUpdateView(generics.CreateAPIView, generics.UpdateAPIView):
    queryset = Worker.objects.all()
    serializer_class = WorkerSerializer
    permission_classes = [permissions.AllowAny] # In production, this should be IsAuthenticated

    def perform_create(self, serializer):
        # You could link to self.request.user here if using auth
        serializer.save()
