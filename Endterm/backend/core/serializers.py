from django.contrib.auth import authenticate, get_user_model, password_validation
from django.db import transaction, IntegrityError
from rest_framework import serializers
from .models import ZodiacSign, Profile, MoodEntry, JournalEntry

User = get_user_model()

class ZodiacSerializer(serializers.ModelSerializer):
    class Meta:
        model = ZodiacSign
        fields = ["id", "name", "slug", "symbol", "element", "dates", "description", "position"]

class ProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    zodiac_name = serializers.CharField(source="zodiac.name", read_only=True, default=None)
    class Meta:
        model = Profile
        fields = ["username", "display_name", "zodiac", "zodiac_name", "bio"]

class SignupSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    class Meta:
        model = User
        fields = ["username", "password"]
    def validate(self, attrs):
        password_validation.validate_password(attrs["password"], User(username=attrs["username"]))
        return attrs
    def create(self, validated_data):
        try:
            with transaction.atomic():
                user = User.objects.create_user(**validated_data)
                Profile.objects.create(user=user)
                return user
        except IntegrityError:
            raise serializers.ValidationError({"username": "This username is already taken."})

class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    def validate(self, attrs):
        user = authenticate(request=self.context.get("request"), **attrs)
        if not user:
            raise serializers.ValidationError("Invalid username or password.")
        return {"user": user}

class AuthResponseSerializer(serializers.Serializer):
    token = serializers.CharField()
    profile = ProfileSerializer()

class MoodSerializer(serializers.ModelSerializer):
    intensity = serializers.IntegerField(min_value=1, max_value=5)
    zodiac_name = serializers.CharField(source="zodiac.name", read_only=True)
    class Meta:
        model = MoodEntry
        fields = ["id","mood","intensity","zodiac","zodiac_name","date","note","created_at"]
        read_only_fields = ["created_at"]

class JournalSerializer(serializers.ModelSerializer):
    body = serializers.CharField(max_length=10000)
    mood_label = serializers.CharField(source="mood_entry.mood", read_only=True, default=None)
    class Meta:
        model = JournalEntry
        fields = ["id","title","body","date","mood_entry","mood_label","created_at","updated_at"]
        read_only_fields = ["created_at","updated_at"]
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        self.fields["mood_entry"].queryset = MoodEntry.objects.filter(owner=request.user) if request and request.user.is_authenticated else MoodEntry.objects.none()
