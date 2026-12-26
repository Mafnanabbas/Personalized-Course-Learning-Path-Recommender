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
    degree_major = models.CharField(max_length=50, blank=True, default='cs')
    past_education = models.CharField(max_length=150, blank=True, default='')
    past_score = models.FloatField(null=True, blank=True)
    subject_scores = models.JSONField(default=dict, blank=True)
    interests = models.TextField(blank=True, default='')
    target_field = models.CharField(max_length=150, blank=True, default='')
    weekly_hours = models.IntegerField(default=10)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} ({self.education_level})"

class Pathway(models.Model):
    LEVEL_CHOICES = [
        ('Matric', 'Matric'),
        ('FSc', 'FSc / Intermediate'),
        ('University', 'University'),
    ]

    code = models.CharField(max_length=50, unique=True)  # e.g., 'mat_ics', 'fsc_cs'
    education_level = models.CharField(max_length=20, choices=LEVEL_CHOICES)
    title = models.CharField(max_length=200)
    subtitle = models.CharField(max_length=200)
    difficulty = models.CharField(max_length=100)
    duration = models.CharField(max_length=100)
    weights = models.JSONField(default=dict)  # e.g., {"Mathematics": 0.9, "Physics": 0.8}
    tags = models.TextField(help_text="Space-separated keywords for TF-IDF matching")
    subjects_to_opt = models.JSONField(default=list)  # e.g., ["OOP", "DSA", "Calculus"]
    description = models.TextField()

    def __str__(self):
        return f"[{self.education_level}] {self.title}"


class SavedPathway(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='saved_pathways')
    pathway = models.ForeignKey(Pathway, on_delete=models.CASCADE)
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'pathway')

    def __str__(self):
        return f"{self.user.username} - {self.pathway.title}"


class CourseTopic(models.Model):
    """Individual topics/chapters inside a course for granular progress tracking."""
    pathway = models.ForeignKey(Pathway, on_delete=models.CASCADE, related_name='topics')
    subject_name = models.CharField(max_length=150)  # e.g., "Data Structures", "Calculus"
    topic_title = models.CharField(max_length=255)   # e.g., "Binary Search Trees"
    order = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ['subject_name', 'order']

    def __str__(self):
        return f"{self.subject_name}: {self.topic_title}"


class UserAcademicRecord(models.Model):
    """
    Stores a user's complete timeline:
    - PAST (Completed Matric, FSc, or previous semesters with scores)
    - PRESENT (Currently enrolled courses/subjects)
    - FUTURE (AI-predicted recommended next steps)
    """
    STAGE_CHOICES = [
        ('Matric', 'Matric (9th / 10th)'),
        ('FSc', 'FSc / Intermediate (11th / 12th)'),
        ('University', 'University Degree'),
    ]
    STATUS_CHOICES = [
        ('past', 'Completed (Past)'),
        ('present', 'Currently Studying (Present)'),
        ('future', 'Recommended (Future)'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='academic_records')
    stage = models.CharField(max_length=20, choices=STAGE_CHOICES)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='past')
    subject_or_course = models.CharField(max_length=200)  # e.g., "Mathematics", "FSc Pre-Engineering", "OOP"
    score = models.FloatField(null=True, blank=True, help_text="Percentage 0-100 (optional for present/future)")
    pathway = models.ForeignKey(Pathway, on_delete=models.SET_NULL, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['stage', 'status', 'subject_or_course']

    def __str__(self):
        return f"{self.user.username} | [{self.status.upper()}] {self.stage} - {self.subject_or_course} ({self.score}%)"


class UserTopicProgress(models.Model):
    """Tracks exact topic-wise completion for every student."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='topic_progress')
    topic = models.ForeignKey(CourseTopic, on_delete=models.CASCADE, related_name='user_progress')
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('user', 'topic')

    def __str__(self):
        status = "Done" if self.is_completed else "Pending"
        return f"{self.user.username} - {self.topic.topic_title} ({status})"