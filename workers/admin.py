from django.contrib import admin
from .models import Worker, WorkerGallery, Review, WorkerVerification, ProviderProfile

@admin.register(WorkerGallery)
class WorkerGalleryAdmin(admin.ModelAdmin):
    list_display = ('worker', 'created_at')
    search_fields = ('worker__name',)

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('worker', 'user', 'rating', 'created_at')
    list_filter = ('rating', 'created_at')
    search_fields = ('worker__name', 'user__email', 'comment')

@admin.register(Worker)
class WorkerAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'hourly_rate', 'rating', 'is_verified')
    list_filter = ('category', 'is_verified')
    search_fields = ('name', 'bio')

@admin.register(WorkerVerification)
class WorkerVerificationAdmin(admin.ModelAdmin):
    list_display = ('worker', 'doc_type', 'status', 'uploaded_at')
    list_filter = ('status', 'doc_type')
    search_fields = ('worker__name', 'note')

@admin.register(ProviderProfile)
class ProviderProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'full_name', 'phone', 'service_category', 'onboarding_completed')
    list_filter = ('onboarding_completed', 'service_category')
    search_fields = ('full_name', 'phone', 'user__email')
