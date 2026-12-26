from django.contrib import admin
from .models import UserProfile, Pathway, SavedPathway, CourseTopic, UserAcademicRecord, UserTopicProgress

@admin.register(Pathway)
class PathwayAdmin(admin.ModelAdmin):
    list_display = ('title', 'education_level', 'difficulty', 'duration')
    list_filter = ('education_level',)
    search_fields = ('title', 'tags', 'description')

admin.site.register(UserProfile)
admin.site.register(SavedPathway)
admin.site.register(CourseTopic)
admin.site.register(UserAcademicRecord)
admin.site.register(UserTopicProgress)