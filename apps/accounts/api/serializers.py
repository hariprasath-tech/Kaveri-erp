"""
DRF Serializers for User Accounts, Profiles, and Roles.
"""

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework import serializers

User = get_user_model()


class UserProfileSerializer(serializers.ModelSerializer):
    roles = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "roles",
            "is_active",
            "is_staff",
            "is_superuser",
        )

    def get_roles(self, obj):
        return list(obj.groups.values_list("name", flat=True))


class UserListSerializer(serializers.ModelSerializer):
    roles = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "roles",
            "is_active",
            "date_joined",
            "last_login",
        )

    def get_roles(self, obj):
        return list(obj.groups.values_list("name", flat=True))


class UserUpdateSerializer(serializers.ModelSerializer):
    roles = serializers.ListField(child=serializers.CharField(), required=False, write_only=True)

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "is_active",
            "roles",
        )
        read_only_fields = ("username", "email")

    def update(self, instance, validated_data):
        roles = validated_data.pop("roles", None)
        instance = super().update(instance, validated_data)
        if roles is not None:
            # Sync groups
            groups = Group.objects.filter(name__in=roles)
            instance.groups.set(groups)
        return instance
