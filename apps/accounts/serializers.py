from django.contrib.auth import password_validation
from rest_framework import serializers
from typing import Any
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import Role, User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "email", "username", "first_name",
                  "last_name", "phone", "role", "date_joined")
        read_only_fields = ("id", "email", "role", "date_joined")


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password2 = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ("username", "email", "first_name",
                  "last_name", "password", "password2")

    def validate_password(self, value):
        password_validation.validate_password(value)
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["password2"]:
            raise serializers.ValidationError(
                {"password2": "Parollar mos emas."})
        return attrs

    def create(self, validated_data):
        validated_data.pop("password2")
        # role ko'rsatilmaydi, shuning uchun default "user" bo'ladi
        return User.objects.create_user(**validated_data)


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["role"] = user.role
        token["username"] = user.username
        return token

    def validate(self, attrs):
        data: dict[str, Any] = {**super().validate(attrs)}
        data["user"] = UserSerializer(self.user).data
        return data


class AccessTokenSerializer(serializers.Serializer):
    """Swagger uchun: refresh javobining ko'rinishi"""
    access = serializers.CharField()


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_old_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Eski parol noto'g'ri.")
        return value

    def validate_new_password(self, value):
        password_validation.validate_password(
            value, self.context["request"].user)
        return value


class AdminUserSerializer(serializers.ModelSerializer):
    """Superadmin userlarni boshqarishi uchun"""

    password = serializers.CharField(
        write_only=True, required=False, min_length=8)

    class Meta:
        model = User
        fields = (
            "id", "username", "email", "first_name", "last_name", "phone",
            "role", "is_active", "date_joined", "last_login", "password",
        )
        read_only_fields = ("id", "date_joined", "last_login")

    def validate_password(self, value):
        password_validation.validate_password(value)
        return value

    def validate(self, attrs):
        # yangi user yaratilayotganda parol majburiy
        if self.instance is None and not attrs.get("password"):
            raise serializers.ValidationError(
                {"password": "Yangi user uchun parol majburiy."})

        # superadmin o'zini tasodifan pastga tushirib yoki bloklab qo'ymasin
        request = self.context["request"]
        if self.instance is not None and self.instance.pk == request.user.pk:
            if attrs.get("role", self.instance.role) != Role.SUPERADMIN:
                raise serializers.ValidationError(
                    {"role": "O'z rolingizni o'zgartira olmaysiz."})
            if attrs.get("is_active", True) is False:
                raise serializers.ValidationError(
                    {"is_active": "O'zingizni bloklay olmaysiz."})
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")
        return User.objects.create_user(password=password, **validated_data)

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        user = super().update(instance, validated_data)
        if password:
            user.set_password(password)
            user.save(update_fields=["password"])
        return user
