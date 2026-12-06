from django.db import models

from django.db import models
from django.contrib.auth.models import User


class UserProfile(models.Model):
    LEVEL_CHOICES = [
        ('Matric', 'Matric (9th / 10th)'),
        ('FSc', 'FSc / Intermediate (11th / 12th)'),
        ('University', 'University Undergraduate'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    education_level = models.CharField(max_length=20, choices=LEVEL_CHOICES, default='FSc')
    subject_scores = models.JSONField(default=dict, blank=True)  # e.g., {"Math": 85, "Physics": 78, "Computer": 92}
    interests = models.TextField(blank=True, default='')
    target_field = models.CharField(max_length=150, blank=True, default='')
    weekly_hours = models.IntegerField(default=10)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} ({self.education_level})"