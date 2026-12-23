from django.contrib.auth.models import User
from rest_framework import serializers

from .models import KBEntry


class RegisterSerializer(serializers.Serializer):
    # Only these four fields are read, so a `role` or `api_key` in the body is ignored.
    username = serializers.CharField(
        max_length=150, validators=[User.username_validator]
    )
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    company_name = serializers.CharField(max_length=255)
    email = serializers.EmailField()

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("Username already exists.")
        return value


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)


class QuerySerializer(serializers.Serializer):
    # max_length matches QueryLog.search_term
    search = serializers.CharField(max_length=255)


class KBEntrySerializer(serializers.ModelSerializer):
    id = serializers.CharField(read_only=True)  # the brief shows id as a string

    class Meta:
        model = KBEntry
        fields = ["id", "question", "answer", "category"]
