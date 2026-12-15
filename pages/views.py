from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import UserProfile
from .ml_engine import analyze_student_profile


def welcome(request):
    return render(request, 'index.html')


def create_account(request):
    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        password = request.POST.get('password')
        career_goals = request.POST.get('career_goals', '')
        existing_skills = request.POST.get('existing_skills', '')
        interests = ", ".join(request.POST.getlist('interests')) or career_goals

        try:
            user = User.objects.create_user(username=email, email=email, password=password)
            user.first_name = first_name
            user.last_name = last_name
            user.save()

            UserProfile.objects.create(
                user=user,
                education_level='FSc',
                subject_scores={"Mathematics": 82, "Physics": 78, "Elective": 85},
                interests=f"{interests}, {existing_skills}".strip(", "),
                target_field=career_goals,
            )

            messages.success(request, 'Account created successfully! Please log in.')
            return redirect('login')
        except Exception:
            messages.error(request, 'Error creating account. That email might already be in use.')

    return render(request, 'create_account.html')


def login_view(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        user = authenticate(request, username=email, password=password)

        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid email or password. Please try again.')

    return render(request, 'login.html')


def logout_view(request):
    logout(request)
    messages.success(request, 'You have been successfully logged out.')
    return redirect('login')


@login_required(login_url='login')
def dashboard(request):
    profile, _ = UserProfile.objects.get_or_create(
        user=request.user,
        defaults={
            "education_level": "FSc",
            "subject_scores": {"Mathematics": 84, "Physics": 79, "Elective": 88},
            "interests": "Coding, Artificial Intelligence, Problem Solving",
        },
    )
    analysis = analyze_student_profile(
        profile.education_level,
        profile.subject_scores,
        profile.interests,
    )
    return render(request, 'dashboard.html', {
        'profile': profile,
        'analysis': analysis,
    })


@login_required(login_url='login')
def learning_path(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    analysis = analyze_student_profile(
        profile.education_level,
        profile.subject_scores,
        profile.interests,
    )
    return render(request, 'learning_path.html', {
        'profile': profile,
        'analysis': analysis,
    })


@login_required(login_url='login')
def saved_courses(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    analysis = analyze_student_profile(
        profile.education_level,
        profile.subject_scores,
        profile.interests,
    )
    return render(request, 'saved_courses.html', {
        'profile': profile,
        'analysis': analysis,
    })


@login_required(login_url='login')
def profile_settings(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        request.user.first_name = request.POST.get('first_name', request.user.first_name)
        request.user.last_name = request.POST.get('last_name', request.user.last_name)
        request.user.save()

        level = request.POST.get('education_level', 'FSc')
        profile.education_level = level
        profile.interests = request.POST.get('interests', '')

        # Extract subject marks based on chosen education level
        if level == 'Matric':
            profile.subject_scores = {
                "Mathematics": int(request.POST.get('score_math') or 0),
                "Physics": int(request.POST.get('score_physics') or 0),
                "Chemistry": int(request.POST.get('score_chemistry') or 0),
                "Computer": int(request.POST.get('score_computer') or 0),
                "Biology": int(request.POST.get('score_biology') or 0),
            }
        elif level == 'FSc':
            profile.subject_scores = {
                "Mathematics": int(request.POST.get('fsc_math') or 0),
                "Physics": int(request.POST.get('fsc_physics') or 0),
                "Elective": int(request.POST.get('fsc_elective') or 0),
            }
        elif level == 'University':
            profile.subject_scores = {
                "Programming": int(request.POST.get('uni_programming') or 0),
                "DSA": int(request.POST.get('uni_dsa') or 0),
                "Math": int(request.POST.get('uni_math') or 0),
                "Database": int(request.POST.get('uni_db') or 0),
            }

        profile.save()
        messages.success(request, f'Marks analyzed for {level} track! Your recommendations have been updated.')
        return redirect('dashboard')

    return render(request, 'profile_settings.html', {'profile': profile})