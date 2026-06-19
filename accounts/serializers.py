from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password

User = get_user_model()


# ── Register ─────────────────────────────────────────────────────────────────
class RegisterSerializer(serializers.ModelSerializer):
    password         = serializers.CharField(write_only=True, validators=[validate_password])
    confirm_password = serializers.CharField(write_only=True)

    class Meta:
        model  = User
        fields = ['name', 'email', 'password', 'confirm_password']

    def validate(self, attrs):
        if attrs['password'] != attrs.pop('confirm_password'):
            raise serializers.ValidationError({'password': 'Passwords do not match.'})
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


# ── Login ────────────────────────────────────────────────────────────────────
class LoginSerializer(serializers.Serializer):
    email    = serializers.EmailField()
    password = serializers.CharField(write_only=True)


# ── Forgot Password ───────────────────────────────────────────────────────────
class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()


class VerifyOTPSerializer(serializers.Serializer):
    email = serializers.EmailField()
    otp   = serializers.CharField(max_length=6, min_length=6)


class ResetPasswordSerializer(serializers.Serializer):
    email     = serializers.EmailField()
    otp       = serializers.CharField(max_length=6, min_length=6)
    password  = serializers.CharField(write_only=True, validators=[validate_password])
    confirm_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError({'password': 'Passwords do not match.'})
        return attrs


# ── Profile ───────────────────────────────────────────────────────────────────
class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model  = User
        fields = ['id', 'name', 'email', 'phone', 'mode', 'is_onboarded', 'date_joined']
        read_only_fields = ['id', 'email', 'date_joined']


# ── Change Password ───────────────────────────────────────────────────────────
class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, validators=[validate_password])
    confirm_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        if attrs['new_password'] != attrs['confirm_password']:
            raise serializers.ValidationError({'new_password': 'Passwords do not match.'})
        return attrs

from .models import Address, Favorite

class AddressSerializer(serializers.ModelSerializer):
    place = serializers.DictField(write_only=True, required=False)
    formatted_address = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Address
        fields = '__all__'
        read_only_fields = ['user', 'formatted_address', 'created_at']

    def validate(self, attrs):
        place = attrs.pop('place', None)
        if place:
            parsed = self._parse_osm_place(place)
            attrs.update({k: v for k, v in parsed.items() if v is not None})
        return attrs

    def _parse_osm_place(self, place):
        address = place.get('address', {}) or {}
        lat = place.get('lat')
        lon = place.get('lon')
        zip_code = address.get('postcode', '')
        city = (
            address.get('city') or
            address.get('town') or
            address.get('village') or
            address.get('county') or
            ''
        )
        address_line = self._build_address_from_place(address, place.get('display_name'))
        return {
            'address_line': address_line,
            'city': city,
            'zip_code': zip_code,
            'latitude': lat,
            'longitude': lon,
        }

    def _build_address_from_place(self, address, display_name=None):
        components = []
        for key in ['city', 'subdistrict', 'district', 'county', 'state', 'postcode', 'country']:
            value = address.get(key)
            if value and value not in components:
                components.append(value)

        if components:
            return ', '.join(components)
        return display_name or ''

    def get_formatted_address(self, obj):
        return obj.address_line

class FavoriteSerializer(serializers.ModelSerializer):
    worker_name = serializers.ReadOnlyField(source='worker.name')
    worker_avatar = serializers.ImageField(source='worker.avatar', read_only=True)
    worker_hourly_rate = serializers.DecimalField(source='worker.hourly_rate', max_digits=10, decimal_places=2, read_only=True)
    worker_rating = serializers.DecimalField(source='worker.rating', max_digits=3, decimal_places=2, read_only=True)

    class Meta:
        model = Favorite
        fields = '__all__'
        read_only_fields = ['user']
