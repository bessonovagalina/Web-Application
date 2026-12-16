from django.conf import settings
from django.db import models

class ZodiacSign(models.Model):
    name = models.CharField(max_length=30, unique=True)
    slug = models.SlugField(unique=True)
    symbol = models.CharField(max_length=8)
    element = models.CharField(max_length=10, choices=[(x,x) for x in ["Fire","Earth","Air","Water"]])
    dates = models.CharField(max_length=50)
    description = models.TextField()
    position = models.PositiveSmallIntegerField(unique=True)
    class Meta:
        ordering = ["position"]
    def __str__(self):
        return self.name

class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    display_name = models.CharField(max_length=80, blank=True)
    zodiac = models.ForeignKey(ZodiacSign, null=True, blank=True, on_delete=models.SET_NULL)
    bio = models.CharField(max_length=300, blank=True)

class MoodEntry(models.Model):
    class Mood(models.TextChoices):
        HAPPY = "happy", "Happy"
        CALM = "calm", "Calm"
        ENERGETIC = "energetic", "Energetic"
        ANXIOUS = "anxious", "Anxious"
        SAD = "sad", "Sad"
        TIRED = "tired", "Tired"
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="moods")
    mood = models.CharField(max_length=15, choices=Mood.choices)
    intensity = models.PositiveSmallIntegerField()
    zodiac = models.ForeignKey(ZodiacSign, on_delete=models.PROTECT, related_name="mood_entries")
    date = models.DateField()
    note = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-date", "-id"]
        constraints = [models.CheckConstraint(condition=models.Q(intensity__gte=1, intensity__lte=5), name="mood_intensity_1_5")]

class JournalEntry(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="journals")
    title = models.CharField(max_length=120)
    body = models.TextField()
    date = models.DateField()
    mood_entry = models.ForeignKey(MoodEntry, null=True, blank=True, on_delete=models.SET_NULL, related_name="journal_entries")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ["-date", "-id"]
