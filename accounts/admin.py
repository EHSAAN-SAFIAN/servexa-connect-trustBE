from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Address, Favorite

@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = ['user', 'label', 'city', 'is_default']
    search_fields = ['user__email', 'address_line', 'city']

@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ['user', 'worker', 'created_at']
    search_fields = ['user__email', 'worker__name']


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering      = ['-date_joined']
    list_display  = ['email', 'name', 'is_active', 'is_staff', 'date_joined']
    list_filter   = ['is_active', 'is_staff', 'is_superuser']
    search_fields = ['email', 'name']

    fieldsets = (
        (None,           {'fields': ('email', 'password')}),
        ('Personal',     {'fields': ('name',)}),
        ('Permissions',  {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'name', 'password'),
        }),
    )
    readonly_fields = ['date_joined', 'last_login']
