from django.contrib import admin
from .models import Category, Worker, WorkerGallery, Review

@admin.register(WorkerGallery)
class WorkerGalleryAdmin(admin.ModelAdmin):
    list_display = ('worker', 'created_at')
    search_fields = ('worker__name',)

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('worker', 'user', 'rating', 'created_at')
    list_filter = ('rating', 'created_at')
    search_fields = ('worker__name', 'user__email', 'comment')

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'created_at', 'updated_at')
    search_fields = ('name',)

@admin.register(Worker)
class WorkerAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'hourly_rate', 'rating', 'is_verified')
    list_filter = ('category', 'is_verified')
    search_fields = ('name', 'bio')
