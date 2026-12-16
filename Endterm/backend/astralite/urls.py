from django.urls import include, path
from rest_framework.routers import DefaultRouter
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from core.views import SignupView, LoginView, LogoutView, ProfileView, ZodiacViewSet, MoodViewSet, JournalViewSet

router = DefaultRouter()
router.register("signs", ZodiacViewSet, basename="signs")
router.register("moods", MoodViewSet, basename="moods")
router.register("journal", JournalViewSet, basename="journal")

urlpatterns = [
    path("api/auth/signup/", SignupView.as_view()),
    path("api/auth/login/", LoginView.as_view()),
    path("api/auth/logout/", LogoutView.as_view()),
    path("api/profile/", ProfileView.as_view()),
    path("api/schema/", SpectacularAPIView.as_view(permission_classes=[]), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema", permission_classes=[]), name="swagger"),
    path("api/", include(router.urls)),
]
