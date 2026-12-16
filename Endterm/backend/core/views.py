from django.db.models import Count, Avg
from rest_framework import viewsets, permissions, status, generics, serializers
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.decorators import action
from drf_spectacular.utils import extend_schema, inline_serializer
from .models import ZodiacSign, Profile, MoodEntry, JournalEntry
from .serializers import ZodiacSerializer, ProfileSerializer, SignupSerializer, LoginSerializer, AuthResponseSerializer, MoodSerializer, JournalSerializer

def auth_response(user):
    token, _ = Token.objects.get_or_create(user=user)
    profile, _ = Profile.objects.get_or_create(user=user)
    return {"token": token.key, "profile": ProfileSerializer(profile).data}

class SignupView(APIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"
    @extend_schema(request=SignupSerializer, responses={201: AuthResponseSerializer})
    def post(self, request):
        serializer = SignupSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(auth_response(serializer.save()), status=status.HTTP_201_CREATED)

class LoginView(APIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"
    @extend_schema(request=LoginSerializer, responses=AuthResponseSerializer)
    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        return Response(auth_response(serializer.validated_data["user"]))

class LogoutView(APIView):
    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        request.auth.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = ProfileSerializer
    def get_object(self):
        profile, _ = Profile.objects.get_or_create(user=self.request.user)
        return profile

class ZodiacViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [permissions.AllowAny]
    queryset = ZodiacSign.objects.all()
    serializer_class = ZodiacSerializer
    filterset_fields = ["element"]
    search_fields = ["name", "description"]
    ordering_fields = ["position", "name"]

class OwnedViewSet(viewsets.ModelViewSet):
    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

class MoodViewSet(OwnedViewSet):
    serializer_class = MoodSerializer
    filterset_fields = ["mood","zodiac","date","intensity"]
    search_fields = ["note","mood","zodiac__name"]
    ordering_fields = ["date","intensity","created_at"]
    def get_queryset(self):
        if not self.request.user.is_authenticated:
            return MoodEntry.objects.none()
        return MoodEntry.objects.filter(owner=self.request.user).select_related("zodiac")
    @extend_schema(responses=inline_serializer(name="MoodSummary", fields={
        "total": serializers.IntegerField(), "average_intensity": serializers.FloatField(allow_null=True),
        "by_mood": serializers.ListField(child=serializers.DictField())}))
    @action(detail=False, methods=["get"], filter_backends=[], pagination_class=None)
    def summary(self, request):
        qs = self.get_queryset()
        return Response({"total": qs.count(), "average_intensity": qs.aggregate(value=Avg("intensity"))["value"],
                         "by_mood": list(qs.values("mood").annotate(count=Count("id")).order_by("-count","mood"))})

class JournalViewSet(OwnedViewSet):
    serializer_class = JournalSerializer
    filterset_fields = ["date","mood_entry"]
    search_fields = ["title","body"]
    ordering_fields = ["date","created_at","updated_at","title"]
    def get_queryset(self):
        if not self.request.user.is_authenticated:
            return JournalEntry.objects.none()
        return JournalEntry.objects.filter(owner=self.request.user).select_related("mood_entry")
