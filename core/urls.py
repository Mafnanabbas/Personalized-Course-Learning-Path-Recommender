"""
URL configuration for core project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from pages import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.welcome, name='welcome'),
    path('create-account/', views.create_account, name='create_account'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('dashboard/learning-path/', views.learning_path, name='learning_path'),
    path('dashboard/saved-courses/', views.saved_courses, name='saved_courses'),
    path('dashboard/settings/', views.profile_settings, name='profile_settings'),
    path('dashboard/learning-path/add-record/', views.add_academic_record, name='add_academic_record'),
    path('api/toggle-topic/<int:topic_id>/', views.toggle_topic_progress, name='toggle_topic_progress'),
    path('api/toggle-save/<int:pathway_id>/', views.toggle_save_pathway, name='toggle_save_pathway'),
    path('dashboard/settings/record/<int:record_id>/update/', views.update_academic_record, name='update_academic_record'),
    path('dashboard/settings/record/<int:record_id>/delete/', views.delete_academic_record, name='delete_academic_record'),
    path('api/complete-subject/', views.complete_subject, name='complete_subject'),
    path('api/start-course/', views.start_course, name='start_course'),
    path('api/toggle-topic-progress/', views.toggle_topic_progress, name='toggle_topic_progress'),
    path('api/dismiss-subject/', views.dismiss_subject, name='dismiss_subject'),
   path(
    'password-reset/',
    auth_views.PasswordResetView.as_view(
        template_name='password_reset.html',
        email_template_name='password_reset_email.txt',
        html_email_template_name='password_reset_email.html',
        subject_template_name='password_reset_subject.txt',
    ),
    name='password_reset',
),
    path('password-reset/done/',
         auth_views.PasswordResetDoneView.as_view(template_name='password_reset_done.html'),
         name='password_reset_done'),
    path('password-reset-confirm/<uidb64>/<token>/',
         auth_views.PasswordResetConfirmView.as_view(template_name='password_reset_confirm.html'),
         name='password_reset_confirm'),
    path('password-reset-complete/',
         auth_views.PasswordResetCompleteView.as_view(template_name='password_reset_complete.html'),
         name='password_reset_complete'),
]