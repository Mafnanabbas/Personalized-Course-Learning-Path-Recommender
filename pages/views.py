from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .ml_engine import analyze_student_profile
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404
import json
from .models import (
    UserProfile,
    Pathway,
    SavedPathway,
    CourseTopic,
    UserAcademicRecord,
    UserTopicProgress,
)

MAJOR_LABELS = {
    'cs': 'BS Computer Science / Software / Computer Engineering',
    'eng': 'BSc Electrical / Mechanical / Civil / Chemical Engineering',
    'med': 'MBBS / BDS / Pharm-D / Biotechnology / Medical',
    'bba': 'BBA / Accounting & Finance / Economics / Business',
    'other': 'Undergraduate Degree',
}

def welcome(request):
    return render(request, 'index.html')


def create_account(request):
    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')

        education_level = request.POST.get('education_level', 'FSc').strip()
        interests = request.POST.get('interests', '').strip()

        # Required Past Education (dropdowns + %)
        past_stage = request.POST.get('past_stage', 'Matric').strip()
        past_education_title = request.POST.get('past_education', '').strip()
        past_education_score = request.POST.get('past_score', '').strip()

        if not past_education_title or not past_education_score:
            messages.error(request, 'Please select your past education and enter your percentage.')
            return render(request, 'create_account.html')

        try:
            past_score_val = float(past_education_score)
        except ValueError:
            messages.error(request, 'Past education percentage must be a valid number.')
            return render(request, 'create_account.html')

        # Current Degree / Program
        university_major_code = request.POST.get('university_major', '').strip()
        current_degree_input = request.POST.get('current_degree', '').strip()
        if education_level == 'University' and not current_degree_input and university_major_code:
            current_degree = MAJOR_LABELS.get(university_major_code, 'University Degree')
        else:
            current_degree = current_degree_input

        # Collect any entered subject scores dynamically (score_mathematics, score_physics, etc.)
        raw_scores = {}
        for key, val in request.POST.items():
            if key.startswith('score_') and val.strip() != '':
                subj_name = key.replace('score_', '').replace('_', ' ').title()
                try:
                    raw_scores[subj_name] = float(val)
                except ValueError:
                    pass

        try:
            # Create User in Supabase
            user = User.objects.create_user(
                username=email,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
            )

            # Save UserProfile for the Scikit-Learn recommendation engine
            UserProfile.objects.update_or_create(
                user=user,
                defaults={
                    'education_level': education_level,
                    'degree_major': university_major_code or 'cs',
                    'past_education': past_education_title,
                    'past_score': past_score_val,
                    'subject_scores': raw_scores,
                    'interests': interests,
                },
            )

            # Save REQUIRED Past Education record
            UserAcademicRecord.objects.create(
                user=user,
                stage=past_stage,
                status='past',
                subject_or_course=past_education_title,
                score=past_score_val,
            )

            # Save Present degree / current program if provided
            if current_degree:
                UserAcademicRecord.objects.create(
                    user=user,
                    stage=education_level,
                    status='present',
                    subject_or_course=current_degree,
                    score=None,
                )

            # Log the user in right away and redirect to Dashboard
            login(request, user)
            messages.success(
                request,
                f'Welcome to PathFinder AI, {first_name}! Your {education_level} roadmap is ready.'
            )
            return redirect('dashboard')

        except Exception as e:
            messages.error(request, f'Could not create account: {e}')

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
    ctx = _get_synced_context(request.user)

    dismissed = request.session.get('dismissed_subjects', [])
    running_names = request.session.get('running_courses', [])
    checked_topics = request.session.get('checked_topics', [])

    analysis = ctx.get('analysis', {})
    all_recs = analysis.get('recommendations', [])

    # 1. Remove dismissed/completed courses
    available_recs = [r for r in all_recs if r['title'] not in dismissed]

    # 2. Match courses you actually started & compute per-course progress
    running_courses = [r for r in available_recs if r['title'] in running_names]
    for c in running_courses:
        subjects = c.get('subjects_to_opt', [])
        total = len(subjects) * 3
        prefix = f"{c['title']}::"
        completed = sum(1 for k in checked_topics if k.startswith(prefix))
        c['completed_topics'] = completed
        c['total_topics'] = total
        c['progress_pct'] = round((completed / total) * 100) if total > 0 else 0

    # 3. Show your real-time running course as the top active card on the Dashboard
    if running_courses:
        analysis['top_recommendation'] = running_courses[0]
    elif available_recs:
        analysis['top_recommendation'] = available_recs[0]
    else:
        analysis['top_recommendation'] = None

    # 4. Sync main Dashboard progress bar with the top active course
    current_top = analysis['top_recommendation']
    if current_top:
        subjects = current_top.get('subjects_to_opt', [])
        total = len(subjects) * 3
        prefix = f"{current_top['title']}::"
        completed = sum(1 for k in checked_topics if k.startswith(prefix))

        ctx['completed_topics'] = completed
        ctx['total_topics'] = total
        ctx['overall_topic_pct'] = round((completed / total) * 100) if total > 0 else 0
    else:
        ctx['completed_topics'] = 0
        ctx['total_topics'] = 0
        ctx['overall_topic_pct'] = 0

    analysis['recommendations'] = available_recs
    ctx['analysis'] = analysis
    ctx['running_courses'] = running_courses

    return render(request, 'dashboard.html', ctx)


@login_required(login_url='login')
def learning_path(request):
    ctx = _get_synced_context(request.user)

    dismissed = request.session.get('dismissed_subjects', [])
    running_names = request.session.get('running_courses', [])

    analysis = ctx.get('analysis', {})
    all_recs = analysis.get('recommendations', [])

    # 1. Remove dismissed courses on the backend
    available_recs = [r for r in all_recs if r['title'] not in dismissed]

    # 2. Split cleanly into Currently Running vs. Suggested (NO DUPLICATES)
    running_courses = [r for r in available_recs if r['title'] in running_names]

    # Fallback: if none manually started yet, auto-show the top non-dismissed match
    if not running_courses and available_recs:
        running_courses = [available_recs[0]]

    running_titles = {r['title'] for r in running_courses}
    suggested_recs = [r for r in available_recs if r['title'] not in running_titles]

    analysis['top_recommendation'] = running_courses[0] if running_courses else None
    analysis['recommendations'] = suggested_recs

    ctx['analysis'] = analysis
    ctx['running_courses'] = running_courses
    ctx['checked_topics'] = request.session.get('checked_topics', [])

    return render(request, 'learning_path.html', ctx)

@login_required(login_url='login')
def saved_courses(request):
    ctx = _get_synced_context(request.user)
    # Only show pathways the user actually bookmarked + all topic progress synced
    saved_recs = [r for r in ctx['analysis']['recommendations'] if r['is_saved']]
    ctx['saved_recs'] = saved_recs
    return render(request, 'saved_courses.html', ctx)

@login_required(login_url='login')
def profile_settings(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        # 1. Check if the user submitted one of the "Add Record" forms
        new_subject = request.POST.get('new_subject', '').strip()
        new_stage = request.POST.get('new_stage', '').strip()
        new_status = request.POST.get('new_status', '').strip()
        new_score_raw = request.POST.get('new_score', '').strip()

        if new_subject and new_stage and new_status:
            score_val = None
            if new_score_raw != '':
                try:
                    score_val = float(new_score_raw)
                except ValueError:
                    messages.error(request, 'Please enter a valid number for the score.')
                    return redirect('profile_settings')

            UserAcademicRecord.objects.create(
                user=request.user,
                stage=new_stage,
                status=new_status,
                subject_or_course=new_subject,
                score=score_val,
            )

            # Keep UserProfile.subject_scores synced for the ML engine
            if score_val is not None:
                scores = dict(profile.subject_scores or {})
                scores[new_subject] = score_val
                profile.subject_scores = scores
                if new_status == 'past' and new_stage in ('Matric', 'FSc'):
                    profile.past_education = new_subject
                    profile.past_score = score_val
                profile.save()

            messages.success(request, f'Added "{new_subject}" to your {new_status} records!')
            return redirect('profile_settings')

        # 2. Otherwise, handle the Main Profile Save form
        request.user.first_name = request.POST.get('first_name', request.user.first_name).strip()
        request.user.last_name = request.POST.get('last_name', request.user.last_name).strip()
        request.user.save()

        new_level = request.POST.get('education_level', profile.education_level).strip()
        interests = request.POST.get('interests', profile.interests).strip()

        profile.education_level = new_level
        profile.interests = interests
        profile.save()

        messages.success(request, f'Profile updated for {profile.education_level} track!')
        return redirect('dashboard')

    # Always fetch fresh Present and Past records for the template
    present_records = UserAcademicRecord.objects.filter(user=request.user, status='present').order_by('-id')
    past_records = UserAcademicRecord.objects.filter(user=request.user, status='past').order_by('-id')

    return render(request, 'profile_settings.html', {
        'profile': profile,
        'present_records': present_records,
        'past_records': past_records,
    })


@login_required(login_url='login')
@require_POST
def update_academic_record(request, record_id):
    rec = get_object_or_404(UserAcademicRecord, id=record_id, user=request.user)
    rec.stage = request.POST.get('stage', rec.stage)
    rec.status = request.POST.get('status', rec.status)
    rec.subject_or_course = request.POST.get('subject_or_course', rec.subject_or_course).strip()
    raw_score = request.POST.get('score', '').strip()
    rec.score = float(raw_score) if raw_score != '' else None
    rec.save()
    messages.success(request, f'Updated "{rec.subject_or_course}".')
    return redirect('profile_settings')


@login_required(login_url='login')
@require_POST
def delete_academic_record(request, record_id):
    rec = get_object_or_404(UserAcademicRecord, id=record_id, user=request.user)
    title = rec.subject_or_course
    rec.delete()
    messages.success(request, f'Deleted "{title}" from your academic records.')
    return redirect('profile_settings')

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

def _get_synced_context(user):
    """Single source of truth for Dashboard, Learning Path, and Saved Courses."""
    profile, _ = UserProfile.objects.get_or_create(user=user)
    past_records = UserAcademicRecord.objects.filter(user=user, status='past')
    present_records = UserAcademicRecord.objects.filter(user=user, status='present')

    # Merge past academic scores with profile scores
    combined_scores = dict(profile.subject_scores or {})
    for rec in past_records:
        if rec.score is not None:
            combined_scores[rec.subject_or_course] = rec.score

    # Weight current degree/courses 3x so ML always matches the active track
    present_text = " ".join(rec.subject_or_course for rec in present_records)
    effective_interests = f"{present_text} {present_text} {present_text} {profile.interests or ''}".strip()

    analysis = analyze_student_profile(
        profile.education_level,
        combined_scores,
        effective_interests,
    )

    # Mark which pathways are bookmarked in Supabase
    saved_ids = set(
        SavedPathway.objects.filter(user=user).values_list('pathway_id', flat=True)
    )
    for rec in analysis.get('recommendations', []):
        rec['is_saved'] = rec.get('db_id') in saved_ids

    # Calculate live topic progress for the top recommended pathway
    top_rec = analysis.get('top_recommendation')
    course_topics_grouped = {}
    covered_topics_list = []
    remaining_topics_list = []
    total_topics = completed_topics = overall_topic_pct = 0

    if top_rec and top_rec.get('db_id'):
        topics = CourseTopic.objects.filter(pathway_id=top_rec['db_id'])
        done_ids = set(
            UserTopicProgress.objects.filter(
                user=user, topic__in=topics, is_completed=True
            ).values_list('topic_id', flat=True)
        )
        total_topics = topics.count()
        completed_topics = len(done_ids)
        overall_topic_pct = (
            int(round((completed_topics / total_topics) * 100)) if total_topics > 0 else 0
        )
        for t in topics:
            item = {
                'id': t.id,
                'subject': t.subject_name,
                'title': t.topic_title,
                'is_completed': t.id in done_ids,
            }
            course_topics_grouped.setdefault(t.subject_name, []).append(item)
            if t.id in done_ids:
                covered_topics_list.append(item)
            else:
                remaining_topics_list.append(item)

    return {
        'profile': profile,
        'analysis': analysis,
        'past_records': past_records,
        'present_records': present_records,
        'saved_ids': saved_ids,
        'saved_count': len(saved_ids),
        'course_topics_grouped': course_topics_grouped,
        'covered_topics_list': covered_topics_list,
        'remaining_topics_list': remaining_topics_list,
        'total_topics': total_topics,
        'completed_topics': completed_topics,
        'overall_topic_pct': overall_topic_pct,
        'next_recommended_course': (
            analysis['recommendations'][1]
            if len(analysis.get('recommendations', [])) > 1
            else None
        ),
    }

@login_required(login_url='login')
@require_POST
def toggle_save_pathway(request, pathway_id):
    pathway = Pathway.objects.get(id=pathway_id)
    obj, created = SavedPathway.objects.get_or_create(user=request.user, pathway=pathway)
    if not created:
        obj.delete()
        is_saved = False
    else:
        is_saved = True

    count = SavedPathway.objects.filter(user=request.user).count()
    return JsonResponse({'ok': True, 'is_saved': is_saved, 'saved_count': count})


@login_required(login_url='login')
@require_POST
def complete_subject(request):
    try:
        data = json.loads(request.body.decode('utf-8')) if request.body else {}
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'error': 'Invalid JSON.'}, status=400)

    subject_name = data.get('subject_name', '').strip()
    score = data.get('score')
    if not subject_name or score is None:
        return JsonResponse({'ok': False, 'error': 'Missing subject or score.'}, status=400)

    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    # 1. Save to Past Path (adjust model name if yours differs)
    UserAcademicRecord.objects.update_or_create(
        user=request.user,
        subject_or_course=subject_name,
        defaults={
            'stage': profile.education_level,
            'status': 'past',
            'score': float(score),
        },
    )

    # 2. Remove from Currently Running & hide from Suggested
    running = list(request.session.get('running_courses', []))
    if subject_name in running:
        running.remove(subject_name)
    request.session['running_courses'] = running

    dismissed = list(request.session.get('dismissed_subjects', []))
    if subject_name not in dismissed:
        dismissed.append(subject_name)
    request.session['dismissed_subjects'] = dismissed

    request.session.modified = True
    return JsonResponse({'ok': True})

@login_required(login_url='login')
@require_POST
def dismiss_subject(request):
    """Dismisses a course on the backend (works for both Currently Running and Suggested courses)."""
    data = json.loads(request.body)
    subject_name = data.get('subject_name', '').strip()

    dismissed = request.session.get('dismissed_subjects', [])
    if subject_name and subject_name not in dismissed:
        dismissed.append(subject_name)
        request.session['dismissed_subjects'] = dismissed

    # Also remove it from Currently Running if it was active
    running = request.session.get('running_courses', [])
    if subject_name in running:
        running.remove(subject_name)
        request.session['running_courses'] = running

    return JsonResponse({'ok': True, 'dismissed': dismissed, 'running': running})


@login_required(login_url='login')
@require_POST
def start_course(request):
    data = json.loads(request.body)
    subject_name = data.get('subject_name', '').strip()

    if not subject_name:
        return JsonResponse({'ok': False, 'error': 'Missing course name.'}, status=400)

    running = list(request.session.get('running_courses', []))
    if subject_name not in running:
        running.append(subject_name)
    request.session['running_courses'] = running

    dismissed = list(request.session.get('dismissed_subjects', []))
    if subject_name in dismissed:
        dismissed.remove(subject_name)
    request.session['dismissed_subjects'] = dismissed

    request.session.modified = True  # Ensures Django persists the list change
    return JsonResponse({'ok': True, 'running': running})

@login_required(login_url='login')
@require_POST
def toggle_topic_progress(request):
    try:
        data = json.loads(request.body.decode('utf-8')) if request.body else {}
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'error': 'Invalid JSON.'}, status=400)

    topic_key = data.get('topic_key', '').strip()
    is_checked = bool(data.get('is_checked', False))
    if not topic_key:
        return JsonResponse({'ok': False, 'error': 'Missing topic_key.'}, status=400)

    checked_topics = list(request.session.get('checked_topics', []))
    if is_checked and topic_key not in checked_topics:
        checked_topics.append(topic_key)
    elif not is_checked and topic_key in checked_topics:
        checked_topics.remove(topic_key)

    request.session['checked_topics'] = checked_topics
    request.session.modified = True
    return JsonResponse({'ok': True, 'checked_topics': checked_topics})