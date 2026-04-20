from django.contrib import admin
from .models import Category, Worker

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'created_at', 'updated_at')
    search_fields = ('name',)

@admin.register(Worker)
class WorkerAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'hourly_rate', 'rating', 'is_verified')
    list_filter = ('category', 'is_verified')
    search_fields = ('name', 'bio')
