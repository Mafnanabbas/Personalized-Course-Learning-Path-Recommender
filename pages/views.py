from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import UserProfile,UserAcademicRecord, CourseTopic, UserTopicProgress
from .ml_engine import analyze_student_profile
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST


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

    # 1. Fetch user's full journey (Past -> Present -> Future)
    past_records = UserAcademicRecord.objects.filter(user=request.user, status='past')
    present_records = UserAcademicRecord.objects.filter(user=request.user, status='present')

    # 2. Merge scores from ALL past records into the ML engine for better guessing
    combined_scores = dict(profile.subject_scores or {})
    for rec in past_records:
        if rec.score is not None:
            combined_scores[rec.subject_or_course] = rec.score

    analysis = analyze_student_profile(
        profile.education_level,
        combined_scores,
        profile.interests,
    )

    # 3. Load topics & completion progress for the top recommended pathway
    top_rec = analysis.get('top_recommendation')
    course_topics_grouped = {}
    overall_topic_pct = 0
    total_topics = 0
    completed_topics = 0

    if top_rec and top_rec.get('db_id'):
        topics = CourseTopic.objects.filter(pathway_id=top_rec['db_id'])
        done_ids = set(
            UserTopicProgress.objects.filter(user=request.user, topic__in=topics, is_completed=True)
            .values_list('topic_id', flat=True)
        )
        total_topics = topics.count()
        completed_topics = len(done_ids)
        overall_topic_pct = int(round((completed_topics / total_topics) * 100)) if total_topics > 0 else 0

        for t in topics:
            course_topics_grouped.setdefault(t.subject_name, []).append({
                'id': t.id,
                'title': t.topic_title,
                'is_completed': t.id in done_ids,
            })

    return render(request, 'learning_path.html', {
        'profile': profile,
        'analysis': analysis,
        'past_records': past_records,
        'present_records': present_records,
        'course_topics_grouped': course_topics_grouped,
        'overall_topic_pct': overall_topic_pct,
        'total_topics': total_topics,
        'completed_topics': completed_topics,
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

@login_required(login_url='login')
@require_POST
def add_academic_record(request):
    stage = request.POST.get('stage', 'Matric')
    status = request.POST.get('status', 'past')
    subject = request.POST.get('subject_or_course', '').strip()
    raw_score = request.POST.get('score', '').strip()
    score = float(raw_score) if raw_score else None

    if subject:
        UserAcademicRecord.objects.create(
            user=request.user,
            stage=stage,
            status=status,
            subject_or_course=subject,
            score=score,
        )
        messages.success(request, f"Added {subject} to your {status} timeline!")
    return redirect('learning_path')


@login_required(login_url='login')
@require_POST
def toggle_topic_progress(request, topic_id):
    topic = CourseTopic.objects.get(id=topic_id)
    prog, _ = UserTopicProgress.objects.get_or_create(user=request.user, topic=topic)
    prog.is_completed = not prog.is_completed
    prog.completed_at = timezone.now() if prog.is_completed else None
    prog.save()

    # Recalculate progress % for this pathway
    all_topics = CourseTopic.objects.filter(pathway=topic.pathway)
    total = all_topics.count()
    done = UserTopicProgress.objects.filter(user=request.user, topic__in=all_topics, is_completed=True).count()
    pct = int(round((done / total) * 100)) if total > 0 else 0

    return JsonResponse({'ok': True, 'is_completed': prog.is_completed, 'completed': done, 'total': total, 'pct': pct})