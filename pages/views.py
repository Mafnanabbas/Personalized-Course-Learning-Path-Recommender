from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import UserProfile

def welcome(request):
    return render(request, 'index.html')
def create_account(request):
    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        password = request.POST.get('password')

        # Setup assessment fields from create_account.html
        career_goals = request.POST.get('career_goals', 'Data Scientist')
        existing_skills = request.POST.get('existing_skills', '')
        interests = ", ".join(request.POST.getlist('interests'))
        past_courses = request.POST.get('past_courses', '')

        try:
            user = User.objects.create_user(username=email, email=email, password=password)
            user.first_name = first_name
            user.last_name = last_name
            user.save()

            UserProfile.objects.create(
                user=user,
                target_role=career_goals,
                existing_skills=existing_skills,
                areas_of_interest=interests,
                past_courses=past_courses,
            )

            messages.success(request, 'Account created successfully! Please log in.')
            return redirect('login')
        except Exception:
            messages.error(request, 'Error creating account. That email might already be in use.')

    return render(request, 'create_account.html')

def login_view(request):
    if request.method == 'POST':
        # Grab the email and password from form
        email = request.POST.get('email')
        password = request.POST.get('password')

        # Check if the user exists in Supabase
        user = authenticate(request, username=email, password=password)

        if user is not None:
            # Securely log them in
            login(request, user)
            # Redirect them to their personalized dashboard (we'll build this next!)
            return redirect('dashboard') 
        else:
            messages.error(request, 'Invalid email or password. Please try again.')
            
    return render(request, 'login.html')

def logout_view(request):
    logout(request)
    messages.success(request, 'You have been successfully logged out.')
    return redirect('login')

@login_required(login_url='login') # Forces unauthenticated users back to the login page
def dashboard(request):
    
    return render(request, 'dashboard.html')
@login_required(login_url='login')
def dashboard(request):
    return render(request, 'dashboard.html')

@login_required(login_url='login')
def learning_path(request):
    return render(request, 'learning_path.html')

@login_required(login_url='login')
def saved_courses(request):
    return render(request, 'saved_courses.html')

@login_required(login_url='login')
@login_required(login_url='login')
def profile_settings(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        request.user.first_name = request.POST.get('first_name', request.user.first_name)
        request.user.last_name = request.POST.get('last_name', request.user.last_name)
        request.user.save()

        profile.target_role = request.POST.get('target_role', profile.target_role)
        profile.experience_level = request.POST.get('experience_level', profile.experience_level)
        profile.existing_skills = request.POST.get('current_skills', profile.existing_skills)
        profile.weekly_hours = int(request.POST.get('weekly_hours', profile.weekly_hours))
        profile.save()

        messages.success(request, 'Profile & AI preferences saved! Your learning path has been updated.')
        return redirect('profile_settings')

    return render(request, 'profile_settings.html', {'profile': profile})