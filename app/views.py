from datetime import timedelta
from django.db.models import Q
from django.contrib import messages
from django.contrib.auth import (
    authenticate,
    login,
    logout,
    get_user_model,
)
from django.contrib.auth.decorators import login_required
from django.db.models import Case, When, Value, IntegerField
from django.http import JsonResponse
from django.shortcuts import (
    render,
    redirect,
    get_object_or_404,
)
from django.utils import timezone

from .models import (
    Course,
    CourseAccess,
    Payment,
    Lesson,
    Student,
    LessonProgress,
    LiveClass,
    Attendance,
    Unit,
    TeacherContribution,
    Teacher,
    Notification,
    Curriculum,
    PublicNotification,
    Subject,
)

from .forms import (
    StudentLoginForm,
    StudentRegistrationForm,
    TeacherLoginForm,
    TeacherContributionForm,
)

User = get_user_model()


# =========================================================
# HOME PAGE
# =========================================================

# =========================================================
# HOME PAGE
# =========================================================

def home(request):

    now = timezone.now()

    public_notifications = PublicNotification.objects.filter(
        is_active=True
    ).filter(
        Q(expires_at__isnull=True) |
        Q(expires_at__gt=now)
    ).order_by(
        '-created_at'
    )

    curricula = Curriculum.objects.filter(
        is_active=True
    ).order_by(
        'name'
    )

    courses = Course.objects.filter(
        is_active=True
    ).select_related(
        'subject',
        'grade',
        'curriculum_level',
        'curriculum_level__curriculum'
    ).order_by(
        'curriculum_level__curriculum__name',
        'curriculum_level__order',
        'grade__name',
        'subject__name',
        'title'
    )

    return render(
        request,
        'app/home.html',
        {
            'public_notifications': public_notifications,
            'curricula': curricula,
            'courses': courses,
        }
    )

def about(request):
    return render(request, "app/about.html")

def contact(request):
    return render(request, "app/contact.html")

def pearson(request):
    return render(request, "app/pearson.html")

def cambridge(request):
    return render(request, "app/cambridge.html")

def ib(request):
    return render(request, "app/ib.html")

def national(request):
    return render(request, "app/national.html")

def international_exam(request):
    return render(request, "app/international-exam.html")

def national_exam(request):
    return render(request, "app/national-exam.html")

# =========================================================
# STUDENT REGISTRATION
# =========================================================

def student_register(request):

    if request.user.is_authenticated:
        return redirect('student_home')

    if request.method == 'POST':

        form = StudentRegistrationForm(request.POST)

        if form.is_valid():

            form.save()

            messages.success(
                request,
                'Your student account has been created successfully. '
                'Please log in to continue.'
            )

            return redirect('student_login')

    else:

        form = StudentRegistrationForm()

    return render(
        request,
        'app/student/student-register.html',
        {
            'form': form
        }
    )


# =========================================================
# STUDENT LOGIN
# =========================================================

def student_login(request):

    # -----------------------------------------------------
    # ALREADY LOGGED IN
    # -----------------------------------------------------

    if request.user.is_authenticated:

        # Already a student
        if hasattr(request.user, 'student_profile'):
            return redirect('student_home')

        # Teacher is logged in.
        # Allow the user to continue to the student login form
        # so they can switch accounts.
        if hasattr(request.user, 'teacher_profile'):
            logout(request)

    # -----------------------------------------------------
    # LOGIN FORM
    # -----------------------------------------------------

    if request.method == 'POST':

        form = StudentLoginForm(request.POST)

        if form.is_valid():

            identifier = form.cleaned_data['identifier']
            password = form.cleaned_data['password']

            user = authenticate(
                request,
                username=identifier,
                password=password
            )

            if user is not None:

                if hasattr(user, 'student_profile'):

                    login(request, user)

                    return redirect('student_home')

                form.add_error(
                    None,
                    'This account is not registered as a student.'
                )

            else:

                form.add_error(
                    None,
                    'Invalid email, username, phone number, or password.'
                )

    else:

        form = StudentLoginForm()

    return render(
        request,
        'app/student/student-login.html',
        {
            'form': form
        }
    )


# =========================================================
# TEACHER LOGIN
# =========================================================

def teacher_login(request):

    # -----------------------------------------------------
    # ALREADY LOGGED IN
    # -----------------------------------------------------

    if request.user.is_authenticated:

        # Already a teacher
        if hasattr(request.user, 'teacher_profile'):
            return redirect('teacher_home')

        # Student is logged in.
        # Log the student out so the teacher login form
        # can be used to switch accounts.
        if hasattr(request.user, 'student_profile'):
            logout(request)

    # -----------------------------------------------------
    # LOGIN FORM
    # -----------------------------------------------------

    if request.method == 'POST':

        form = TeacherLoginForm(request.POST)

        if form.is_valid():

            identifier = form.cleaned_data['identifier'].strip()
            password = form.cleaned_data['password']

            # -------------------------------------------------
            # FIND USER BY USERNAME, EMAIL, OR PHONE
            # -------------------------------------------------

            user = User.objects.filter(
                username__iexact=identifier
            ).first()

            if user is None:

                user = User.objects.filter(
                    email__iexact=identifier
                ).first()

            if user is None:

                user = User.objects.filter(
                    phone=identifier
                ).first()

            # -------------------------------------------------
            # USER NOT FOUND
            # -------------------------------------------------

            if user is None:

                form.add_error(
                    None,
                    'No account was found with that username, email, or phone number.'
                )

            # -------------------------------------------------
            # CHECK PASSWORD
            # -------------------------------------------------

            elif not user.check_password(password):

                form.add_error(
                    None,
                    'Invalid password.'
                )

            # -------------------------------------------------
            # CHECK ACTIVE
            # -------------------------------------------------

            elif not user.is_active:

                form.add_error(
                    None,
                    'This account is inactive.'
                )

            # -------------------------------------------------
            # CHECK TEACHER PROFILE
            # -------------------------------------------------

            elif not hasattr(user, 'teacher_profile'):

                form.add_error(
                    None,
                    'This account is not registered as a teacher.'
                )

            # -------------------------------------------------
            # LOGIN
            # -------------------------------------------------

            else:

                login(
                    request,
                    user
                )

                return redirect(
                    'teacher_home'
                )

    else:

        form = TeacherLoginForm()

    return render(
        request,
        'app/teacher/teacher-login.html',
        {
            'form': form
        }
    )


# =========================================================
# TEACHER COURSE DETAIL
# =========================================================

@login_required
def teacher_course_detail(request, course_id):

    # -----------------------------------------------------
    # CHECK TEACHER
    # -----------------------------------------------------

    if not hasattr(request.user, 'teacher_profile'):

        logout(request)

        return redirect('teacher_login')

    teacher = request.user.teacher_profile

    # -----------------------------------------------------
    # GET COURSE
    # ONLY IF ASSIGNED TO THIS TEACHER
    # -----------------------------------------------------

    course = get_object_or_404(
        Course.objects.select_related(
            'subject',
            'grade',
        ).prefetch_related(
            'units__lessons',
            'live_classes',
        ),
        id=course_id,
        teachers=teacher,
        is_active=True,
    )

    # -----------------------------------------------------
    # GET COURSE UNITS
    # -----------------------------------------------------

    units = course.units.prefetch_related(
        'lessons'
    ).all()

    # -----------------------------------------------------
    # GET LIVE CLASSES
    # -----------------------------------------------------

    live_classes = course.live_classes.select_related(
        'lesson'
    ).order_by(
        'scheduled_start'
    )

    # -----------------------------------------------------
    # RENDER
    # -----------------------------------------------------

    return render(
        request,
        'app/teacher/teacher-course-detail.html',
        {
            'teacher': teacher,
            'course': course,
            'units': units,
            'live_classes': live_classes,
        }
    )


# =========================================================
# TEACHER ADD CONTRIBUTION
# =========================================================

@login_required
def teacher_add_note(request, lesson_id):

    # -----------------------------------------------------
    # CHECK TEACHER
    # -----------------------------------------------------

    if not hasattr(request.user, 'teacher_profile'):

        logout(request)

        return redirect('teacher_login')

    teacher = request.user.teacher_profile

    # -----------------------------------------------------
    # GET LESSON
    # -----------------------------------------------------

    lesson = get_object_or_404(
        Lesson.objects.select_related(
            'unit__course'
        ),
        id=lesson_id,
        is_active=True
    )

    course = lesson.unit.course

    # -----------------------------------------------------
    # CHECK TEACHER IS ASSIGNED TO THIS COURSE
    # -----------------------------------------------------

    if not course.teachers.filter(
        id=teacher.id
    ).exists():

        messages.error(
            request,
            'You are not assigned to this course.'
        )

        return redirect(
            'teacher_home'
        )

    # -----------------------------------------------------
    # HANDLE FORM SUBMISSION
    # -----------------------------------------------------

    if request.method == 'POST':

        form = TeacherContributionForm(
            request.POST
        )

        if form.is_valid():

            contribution = form.save(
                commit=False
            )

            # -------------------------------------------------
            # ASSIGN TEACHER
            # -------------------------------------------------

            contribution.teacher = teacher

            # -------------------------------------------------
            # ASSIGN LESSON
            # -------------------------------------------------

            contribution.lesson = lesson

            # -------------------------------------------------
            # IMPORTANT:
            # NEW CONTRIBUTIONS ARE NOT APPROVED.
            # ADMIN MUST APPROVE THEM BEFORE STUDENTS
            # CAN SEE THEM.
            # -------------------------------------------------

            contribution.is_approved = False

            # -------------------------------------------------
            # SAVE CONTRIBUTION
            # -------------------------------------------------

            contribution.save()

            messages.success(
                request,
                'Your contribution has been submitted successfully. '
                'It is waiting for admin approval.'
            )

            return redirect(
                'teacher_course_detail',
                course_id=course.id
            )

    else:

        form = TeacherContributionForm()

    # -----------------------------------------------------
    # DISPLAY FORM
    # -----------------------------------------------------

    return render(
        request,
        'app/teacher/teacher-add-note.html',
        {
            'teacher': teacher,
            'course': course,
            'lesson': lesson,
            'form': form,
        }
    )


# =========================================================
# TEACHER HOME
# =========================================================

@login_required
def teacher_home(request):

    # -----------------------------------------------------
    # CHECK TEACHER
    # -----------------------------------------------------

    if not hasattr(request.user, 'teacher_profile'):

        logout(request)

        return redirect('teacher_login')

    teacher = request.user.teacher_profile

    # -----------------------------------------------------
    # CURRENT TIME
    # -----------------------------------------------------

    now = timezone.now()

    # =====================================================
    # LMS NOTIFICATIONS
    # =====================================================

    notifications = Notification.objects.filter(
        recipient=request.user,
        is_read=False
    ).filter(
        Q(expires_at__isnull=True) |
        Q(expires_at__gt=now)
    ).order_by(
        '-created_at'
    )

    # =====================================================
    # PUBLIC NOTIFICATIONS
    # =====================================================

    public_notifications = PublicNotification.objects.filter(
        is_active=True
    ).filter(
        Q(expires_at__isnull=True) |
        Q(expires_at__gt=now)
    ).order_by(
        '-created_at'
    )

    # -----------------------------------------------------
    # GET TEACHER'S ACTIVE COURSES
    # -----------------------------------------------------

    courses = Course.objects.filter(
        teachers=teacher,
        is_active=True
    ).select_related(
        'subject',
        'grade'
    ).prefetch_related(
        'live_classes'
    ).distinct()

    # -----------------------------------------------------
    # TEACHER CONTRIBUTIONS
    # -----------------------------------------------------

    contributions = TeacherContribution.objects.filter(
        teacher=teacher
    )

    # -----------------------------------------------------
    # CONTRIBUTION COUNTS
    # -----------------------------------------------------

    total_contributions = contributions.count()

    pending_contributions = contributions.filter(
        is_approved=False
    ).count()

    approved_contributions = contributions.filter(
        is_approved=True
    ).count()

    # -----------------------------------------------------
    # UPCOMING / LIVE CLASSES
    # -----------------------------------------------------

    upcoming_live_classes = LiveClass.objects.filter(
        course__teachers=teacher,
        course__is_active=True,
        scheduled_end__gte=now
    ).select_related(
        'course',
        'lesson'
    ).exclude(
        status='Cancelled'
    ).order_by(
        'scheduled_start'
    )

    # -----------------------------------------------------
    # RENDER
    # -----------------------------------------------------

    return render(
        request,
        'app/teacher/teacher-home.html',
        {
            'teacher': teacher,
            'courses': courses,

            # Contribution statistics
            'total_contributions': total_contributions,
            'pending_contributions': pending_contributions,
            'approved_contributions': approved_contributions,

            # Live classes
            'upcoming_live_classes': upcoming_live_classes,

            # Current time
            'now': now,

            # Public notifications
            'public_notifications': public_notifications,

            # LMS notifications
            'notifications': notifications,
        }
    )


# =========================================================
# TEACHER JOIN LIVE CLASS
# =========================================================

@login_required
def teacher_join_live_class(request, live_class_id):
    """
    Allow an assigned teacher to join a live class
    during its valid live window.
    """

    try:
        teacher = request.user.teacher_profile

    except Teacher.DoesNotExist:

        return redirect(
            "teacher_login"
        )

    live_class = get_object_or_404(
        LiveClass.objects.select_related(
            "course",
            "lesson"
        ),
        id=live_class_id
    )

    # Make sure this teacher is assigned to the course

    if not live_class.course.teachers.filter(
        id=teacher.id
    ).exists():

        return redirect(
            "teacher_home"
        )

    now = timezone.now()

    # Class has not started

    if now < live_class.scheduled_start:

        messages.warning(
            request,
            "This live class has not started yet."
        )

        return redirect(
            "teacher_home"
        )

    # Class has already ended

    if now > live_class.scheduled_end:

        messages.warning(
            request,
            "This live class has already ended."
        )

        return redirect(
            "teacher_home"
        )

    # Meeting URL must exist

    if not live_class.meeting_url:

        messages.error(
            request,
            "The meeting link is not available for this live class."
        )

        return redirect(
            "teacher_home"
        )

    # Open the SAME meeting URL used by students

    return redirect(
        live_class.meeting_url
    )


# =========================================================
# TEACHER LOGOUT
# =========================================================

def teacher_logout(request):

    logout(request)

    return redirect(
        'teacher_login'
    )


# =========================================================
# STUDENT LOGOUT
# =========================================================

def student_logout(request):

    logout(request)

    return redirect(
        'student_login'
    )


# =========================================================
# STUDENT HOME
# =========================================================

@login_required
def student_home(request):

    if not hasattr(request.user, 'student_profile'):

        logout(request)

        return redirect('student_login')

    student = request.user.student_profile

    # =====================================================
    # CURRENT TIME
    # =====================================================

    now = timezone.now()

    # =====================================================
    # PUBLIC NOTIFICATIONS
    # =====================================================

    public_notifications = PublicNotification.objects.filter(
        is_active=True
    ).filter(
        Q(expires_at__isnull=True) |
        Q(expires_at__gt=now)
    ).order_by(
        '-created_at'
    )

    # =====================================================
    # LMS NOTIFICATIONS
    # =====================================================

    notifications = Notification.objects.filter(
        recipient=request.user,
        is_read=False
    ).filter(
        Q(expires_at__isnull=True) |
        Q(expires_at__gt=now)
    ).order_by(
        '-created_at'
    )

    # =====================================================
    # MY ACTIVE COURSES
    # =====================================================

    courses = Course.objects.filter(
        student_accesses__student=student,
        student_accesses__is_active=True
    ).select_related(
        'subject',
        'grade'
    ).distinct()

    # =====================================================
    # COURSES AVAILABLE FOR STUDENT'S GRADE
    # =====================================================

    available_courses = Course.objects.filter(
        grade=student.grade,
        is_active=True
    ).select_related(
        'subject',
        'grade'
    ).exclude(
        student_accesses__student=student,
        student_accesses__is_active=True
    ).distinct()

    # =====================================================
    # UPCOMING / LIVE CLASSES
    # =====================================================

    upcoming_live_classes = LiveClass.objects.filter(
        course__student_accesses__student=student,
        course__student_accesses__is_active=True,
        scheduled_end__gte=now
    ).select_related(
        'course',
        'lesson'
    ).exclude(
        status='Cancelled'
    ).order_by(
        'scheduled_start'
    ).distinct()

    # =====================================================
    # APPROVED TEACHER CONTRIBUTIONS
    # =====================================================

    teacher_contributions = TeacherContribution.objects.filter(
        lesson__unit__course__student_accesses__student=student,
        lesson__unit__course__student_accesses__is_active=True,
        is_approved=True
    ).select_related(
        'teacher',
        'teacher__user',
        'lesson',
        'lesson__unit',
        'lesson__unit__course'
    ).order_by(
        '-created_at'
    ).distinct()

    # =====================================================
    # RENDER
    # =====================================================

    return render(
        request,
        'app/student/student-home.html',
        {
            'student': student,

            # Courses
            'courses': courses,
            'available_courses': available_courses,

            # Live Classes
            'upcoming_live_classes': upcoming_live_classes,

            # Teacher Contributions
            'teacher_contributions': teacher_contributions,

            # Public Notifications
            'public_notifications': public_notifications,

            # LMS Notifications
            'notifications': notifications,

            # Current Time
            'now': now,
        }
    )


# =========================================================
# STUDENT COURSES
# =========================================================

@login_required
def student_courses(request):

    if not hasattr(request.user, 'student_profile'):

        logout(request)

        return redirect('student_login')

    student = request.user.student_profile

    courses = Course.objects.filter(
        student_accesses__student=student,
        student_accesses__is_active=True
    ).select_related(
        'subject',
        'grade'
    ).prefetch_related(
        'live_classes'
    ).distinct()

    now = timezone.now()

    # -----------------------------------------------------
    # PREPARE LIVE CLASS INFORMATION
    # -----------------------------------------------------

    course_live_classes = {}

    for course in courses:

        live_class = course.live_classes.filter(
            scheduled_end__gte=now
        ).exclude(
            status='Cancelled'
        ).order_by(
            'scheduled_start'
        ).first()

        if live_class:

            # ---------------------------------------------
            # CURRENTLY LIVE
            # ---------------------------------------------

            if (
                live_class.scheduled_start <= now
                and now <= live_class.scheduled_end
            ):

                live_status = 'live'

            # ---------------------------------------------
            # UPCOMING
            # ---------------------------------------------

            elif live_class.scheduled_start > now:

                live_status = 'upcoming'

            else:

                live_status = None

            if live_status:

                course_live_classes[course.id] = {
                    'live_class': live_class,
                    'status': live_status,
                }

    return render(
        request,
        'app/student/student-courses.html',
        {
            'student': student,
            'courses': courses,
            'course_live_classes': course_live_classes,
            'now': now,
        }
    )


# =========================================================
# AVAILABLE COURSES
# =========================================================

@login_required
def available_courses(request):

    if not hasattr(request.user, 'student_profile'):

        logout(request)

        return redirect('student_login')

    student = request.user.student_profile

    courses = Course.objects.filter(
        grade=student.grade,
        is_active=True
    ).select_related(
        'subject',
        'grade'
    ).exclude(
        student_accesses__student=student,
        student_accesses__is_active=True
    ).distinct()

    return render(
        request,
        'app/student/available-courses.html',
        {
            'student': student,
            'courses': courses,
        }
    )


# =========================================================
# COURSE DETAIL
# =========================================================

@login_required
def course_detail(request, course_id):

    if not hasattr(request.user, 'student_profile'):

        logout(request)

        return redirect('student_login')

    student = request.user.student_profile

    course = get_object_or_404(
        Course.objects.select_related(
            'subject',
            'grade'
        ),
        id=course_id,
        is_active=True
    )

    # -----------------------------------------------------
    # CHECK ACTIVE COURSE ACCESS
    # -----------------------------------------------------

    has_access = CourseAccess.objects.filter(
        student=student,
        course=course,
        is_active=True
    ).exists()
    

    # -----------------------------------------------------
    # STUDENT ALREADY HAS ACCESS
    # -----------------------------------------------------

    if has_access:

        return redirect(
            'student_course_detail',
            course_id=course.id
        )

    # -----------------------------------------------------
    # STUDENT DOES NOT HAVE ACCESS
    # -----------------------------------------------------

    return render(
        request,
        'app/student/course-detail.html',
        {
            'student': student,
            'course': course,
            'has_access': False,
        }
    )


# =========================================================
# COURSE PAYMENT
# =========================================================

@login_required
def course_payment(request, course_id):

    if not hasattr(request.user, 'student_profile'):

        logout(request)

        return redirect('student_login')

    student = request.user.student_profile

    course = get_object_or_404(
        Course,
        id=course_id,
        is_active=True
    )

    # -----------------------------------------------------
    # CHECK ACTIVE COURSE ACCESS
    # -----------------------------------------------------

    if CourseAccess.objects.filter(
        student=student,
        course=course,
        is_active=True
    ).exists():

        messages.info(
            request,
            'You already have access to this course.'
        )

        return redirect(
            'student_courses'
        )

    # -----------------------------------------------------
    # LATEST PAYMENT
    # -----------------------------------------------------

    latest_payment = Payment.objects.filter(
        student=student,
        course=course
    ).order_by(
        '-created_at'
    ).first()

    # -----------------------------------------------------
    # PENDING PAYMENT
    # -----------------------------------------------------

    pending_payment = Payment.objects.filter(
        student=student,
        course=course,
        status='Pending'
    ).order_by(
        '-created_at'
    ).first()

    # -----------------------------------------------------
    # SUBMIT PAYMENT
    # -----------------------------------------------------

    if request.method == 'POST':

        transaction_id = request.POST.get(
            'transaction_id',
            ''
        ).strip()

        if not transaction_id:

            messages.error(
                request,
                'Please enter your transaction ID.'
            )

        else:

            if pending_payment:

                pending_payment.transaction_id = transaction_id

                pending_payment.save(
                    update_fields=[
                        'transaction_id'
                    ]
                )

            else:

                Payment.objects.create(
                    student=student,
                    course=course,
                    amount=course.price,
                    status='Pending',
                    transaction_id=transaction_id
                )

            messages.success(
                request,
                'Your payment information has been submitted successfully. '
                'It is now waiting for verification.'
            )

            return redirect(
                'student_payment_status'
            )

    # -----------------------------------------------------
    # PAYMENT PAGE
    # -----------------------------------------------------

    return render(
        request,
        'app/student/course-payment.html',
        {
            'student': student,
            'course': course,
            'payment': pending_payment,
            'latest_payment': latest_payment,
        }
    )


# =========================================================
# STUDENT PAYMENT STATUS
# =========================================================

@login_required
def student_payment_status(request):

    if not hasattr(request.user, 'student_profile'):

        logout(request)

        return redirect('student_login')

    student = request.user.student_profile

    payments = Payment.objects.filter(
        student=student
    ).select_related(
        'course'
    ).order_by(
        '-created_at'
    )

    active_course_ids = set(
        CourseAccess.objects.filter(
            student=student,
            is_active=True
        ).values_list(
            'course_id',
            flat=True
        )
    )

    return render(
        request,
        'app/student/student-payment-status.html',
        {
            'student': student,
            'payments': payments,
            'active_course_ids': active_course_ids,
        }
    )


# =========================================================
# STUDENT COURSE DETAIL
# =========================================================

@login_required
def student_course_detail(request, course_id):

    if not hasattr(request.user, 'student_profile'):

        logout(request)

        return redirect('student_login')

    student = request.user.student_profile

    # -----------------------------------------------------
    # GET COURSE
    # -----------------------------------------------------

    course = get_object_or_404(
        Course.objects.select_related(
            'subject',
            'grade'
        ),
        id=course_id,
        is_active=True
    )

    # -----------------------------------------------------
    # CHECK ACTIVE COURSE ACCESS
    # -----------------------------------------------------

    has_access = CourseAccess.objects.filter(
        student=student,
        course=course,
        is_active=True
    ).exists()

    # -----------------------------------------------------
    # NO ACCESS
    # -----------------------------------------------------

    if not has_access:

        return render(
            request,
            'app/student/course-detail.html',
            {
                'student': student,
                'course': course,
                'has_access': False,
            }
        )

    # -----------------------------------------------------
    # COURSE UNITS AND LESSONS
    # -----------------------------------------------------

    units = course.units.prefetch_related(
        'lessons'
    ).all()

    # -----------------------------------------------------
    # COURSE PROGRESS
    # -----------------------------------------------------

    total_lessons = 0
    completed_lessons = 0
    completed_lesson_ids = set()

    for unit in units:

        for lesson in unit.lessons.all():

            total_lessons += 1

            if LessonProgress.objects.filter(
                student=student,
                lesson=lesson,
                completed=True
            ).exists():

                completed_lessons += 1

                completed_lesson_ids.add(
                    lesson.id
                )

    # -----------------------------------------------------
    # CALCULATE COURSE PROGRESS
    # -----------------------------------------------------

    if total_lessons > 0:

        course_progress = round(
            (completed_lessons / total_lessons) * 100
        )

    else:

        course_progress = 0

    # =====================================================
    # LIVE CLASSES
    # =====================================================

    now = timezone.now()

    live_classes = LiveClass.objects.filter(
        course=course
    ).select_related(
        'lesson'
    ).order_by(
        'scheduled_start'
    )

    # -----------------------------------------------------
    # PREPARE LIVE CLASS INFORMATION
    # -----------------------------------------------------

    live_class_info = []

    for live_class in live_classes:

        # ---------------------------------------------
        # CANCELLED
        # ---------------------------------------------

        if live_class.status == 'Cancelled':

            display_status = 'Cancelled'

        # ---------------------------------------------
        # UPCOMING
        # ---------------------------------------------

        elif now < live_class.scheduled_start:

            display_status = 'Scheduled'

        # ---------------------------------------------
        # LIVE NOW
        # ---------------------------------------------

        elif (
            live_class.scheduled_start
            <= now
            <= live_class.scheduled_end
        ):

            display_status = 'Live'

        # ---------------------------------------------
        # COMPLETED
        # ---------------------------------------------

        else:

            display_status = 'Completed'

        # ---------------------------------------------
        # CAN JOIN
        # ---------------------------------------------

        can_join = (
            display_status == 'Live'
            and bool(live_class.meeting_url)
        )

        live_class_info.append({
            'live_class': live_class,
            'display_status': display_status,
            'can_join': can_join,
        })

    # -----------------------------------------------------
    # FIND CURRENT OR NEXT LIVE CLASS
    # -----------------------------------------------------

    active_live_class = None

    for item in live_class_info:

        if item['display_status'] in [
            'Live',
            'Scheduled'
        ]:

            active_live_class = item

            break

    # =====================================================
    # LIVE CLASS ATTENDANCE SUMMARY
    # =====================================================

    total_live_classes = LiveClass.objects.filter(
        course=course
    ).exclude(
        status='Cancelled'
    ).count()

    attended_live_classes = Attendance.objects.filter(
        student=student,
        live_class__course=course,
        attended=True
    ).exclude(
        live_class__status='Cancelled'
    ).count()

    # -----------------------------------------------------
    # MISSED LIVE CLASSES
    # -----------------------------------------------------

    missed_live_classes = (
        total_live_classes - attended_live_classes
    )

    if missed_live_classes < 0:

        missed_live_classes = 0

    # -----------------------------------------------------
    # ATTENDANCE PERCENTAGE
    # -----------------------------------------------------

    if total_live_classes > 0:

        attendance_percentage = round(
            (attended_live_classes / total_live_classes) * 100
        )

    else:

        attendance_percentage = 0

    # =====================================================
    # RENDER COURSE DETAIL
    # =====================================================

    return render(
        request,
        'app/student/student-course-detail.html',
        {
            'student': student,
            'course': course,
            'units': units,
            'has_access': True,

            # -------------------------------------------------
            # COURSE PROGRESS
            # -------------------------------------------------

            'total_lessons': total_lessons,
            'completed_lessons': completed_lessons,
            'course_progress': course_progress,
            'completed_lesson_ids': completed_lesson_ids,

            # -------------------------------------------------
            # LIVE CLASSES
            # -------------------------------------------------

            'live_classes': live_classes,
            'live_class_info': live_class_info,
            'active_live_class': active_live_class,
            'now': now,

            # -------------------------------------------------
            # ATTENDANCE
            # -------------------------------------------------

            'total_live_classes': total_live_classes,
            'attended_live_classes': attended_live_classes,
            'missed_live_classes': missed_live_classes,
            'attendance_percentage': attendance_percentage,
        }
    )


# =========================================================
# STUDENT LESSON DETAIL
# =========================================================

@login_required
def student_lesson_detail(request, lesson_id):

    # -----------------------------------------------------
    # CHECK STUDENT
    # -----------------------------------------------------

    if not hasattr(request.user, 'student_profile'):

        logout(request)

        return redirect('student_login')

    student = request.user.student_profile

    # -----------------------------------------------------
    # GET LESSON
    # -----------------------------------------------------

    lesson = get_object_or_404(
        Lesson.objects.select_related(
            'unit__course',
            'unit__course__subject',
            'unit__course__grade'
        ),
        id=lesson_id,
        is_active=True
    )

    course = lesson.unit.course

    # -----------------------------------------------------
    # CHECK COURSE ACCESS
    # -----------------------------------------------------

    has_access = CourseAccess.objects.filter(
        student=student,
        course=course,
        is_active=True
    ).exists()

    if not has_access:

        messages.error(
            request,
            'You do not have access to this lesson.'
        )

        return redirect(
            'course_detail',
            course_id=course.id
        )

    # =====================================================
    # APPROVED TEACHER CONTRIBUTIONS
    # =====================================================

    teacher_contributions = TeacherContribution.objects.filter(
        lesson=lesson,
        is_approved=True
    ).select_related(
        'teacher',
        'teacher__user'
    ).order_by(
        '-created_at'
    )

    # -----------------------------------------------------
    # GET OR CREATE PROGRESS
    # -----------------------------------------------------

    progress, created = LessonProgress.objects.get_or_create(
        student=student,
        lesson=lesson
    )

    # -----------------------------------------------------
    # GET ALL ACTIVE LESSONS
    # -----------------------------------------------------

    lessons = list(
        Lesson.objects.filter(
            unit__course=course,
            is_active=True
        ).select_related(
            'unit'
        ).order_by(
            'unit__order',
            'order',
            'id'
        )
    )

    # -----------------------------------------------------
    # CURRENT LESSON
    # -----------------------------------------------------

    current_index = lessons.index(lesson)

    # -----------------------------------------------------
    # PREVIOUS LESSON
    # -----------------------------------------------------

    previous_lesson = (
        lessons[current_index - 1]
        if current_index > 0
        else None
    )

    # -----------------------------------------------------
    # NEXT LESSON
    # -----------------------------------------------------

    next_lesson = (
        lessons[current_index + 1]
        if current_index < len(lessons) - 1
        else None
    )

    # -----------------------------------------------------
    # RENDER
    # -----------------------------------------------------

    return render(
        request,
        'app/student/student-lesson-detail.html',
        {
            'student': student,
            'lesson': lesson,
            'unit': lesson.unit,
            'course': course,
            'progress': progress,
            'previous_lesson': previous_lesson,
            'next_lesson': next_lesson,

            # -------------------------------------------------
            # APPROVED TEACHER CONTRIBUTIONS
            # -------------------------------------------------

            'teacher_contributions': teacher_contributions,
        }
    )


# =========================================================
# MARK LESSON COMPLETE
# =========================================================

@login_required
def mark_lesson_complete(request, lesson_id):

    if request.method != 'POST':

        return redirect(
            'student_home'
        )

    # -----------------------------------------------------
    # CHECK STUDENT
    # -----------------------------------------------------

    if not hasattr(request.user, 'student_profile'):

        logout(request)

        return redirect(
            'student_login'
        )

    student = request.user.student_profile

    # -----------------------------------------------------
    # GET LESSON
    # -----------------------------------------------------

    lesson = get_object_or_404(
        Lesson,
        id=lesson_id,
        is_active=True
    )

    course = lesson.unit.course

    # -----------------------------------------------------
    # CHECK COURSE ACCESS
    # -----------------------------------------------------

    has_access = CourseAccess.objects.filter(
        student=student,
        course=course,
        is_active=True
    ).exists()

    if not has_access:

        messages.error(
            request,
            'You do not have access to this lesson.'
        )

        return redirect(
            'available_courses'
        )

    # -----------------------------------------------------
    # CREATE OR UPDATE PROGRESS
    # -----------------------------------------------------

    progress, created = LessonProgress.objects.get_or_create(
        student=student,
        lesson=lesson
    )

    # -----------------------------------------------------
    # MARK LESSON AS COMPLETE
    # -----------------------------------------------------

    progress.completed = True
    progress.progress_percent = 100

    progress.save()

    messages.success(
        request,
        'Lesson marked as complete.'
    )

    return redirect(
        'student_lesson_detail',
        lesson_id=lesson.id
    )


# =========================================================
# LIVE CLASS LIST
# =========================================================

@login_required
def student_live_classes(request, course_id):

    if not hasattr(request.user, 'student_profile'):

        logout(request)

        return redirect('student_login')

    student = request.user.student_profile

    # -----------------------------------------------------
    # GET COURSE
    # -----------------------------------------------------

    course = get_object_or_404(
        Course.objects.select_related(
            'subject',
            'grade'
        ),
        id=course_id,
        is_active=True
    )

    # -----------------------------------------------------
    # CHECK COURSE ACCESS
    # -----------------------------------------------------

    has_access = CourseAccess.objects.filter(
        student=student,
        course=course,
        is_active=True
    ).exists()

    if not has_access:

        messages.error(
            request,
            'You do not have access to this course.'
        )

        return redirect(
            'course_detail',
            course_id=course.id
        )

    # -----------------------------------------------------
    # GET LIVE CLASSES
    # -----------------------------------------------------

    live_classes = list(
        LiveClass.objects.filter(
            course=course
        ).select_related(
            'lesson'
        ).order_by(
            'scheduled_start'
        )
    )

    now = timezone.now()

    # -----------------------------------------------------
    # CALCULATE DISPLAY STATUS
    # -----------------------------------------------------

    for live_class in live_classes:

        # ---------------------------------------------
        # ADMIN CANCELLED CLASS
        # ---------------------------------------------

        if live_class.status == 'Cancelled':

            live_class.display_status = 'Cancelled'

        # ---------------------------------------------
        # BEFORE START TIME
        # ---------------------------------------------

        elif now < live_class.scheduled_start:

            live_class.display_status = 'Scheduled'

        # ---------------------------------------------
        # CURRENTLY INSIDE LIVE WINDOW
        # ---------------------------------------------

        elif (
            live_class.scheduled_start
            <= now
            <= live_class.scheduled_end
        ):

            live_class.display_status = 'Live'

        # ---------------------------------------------
        # AFTER END TIME
        # ---------------------------------------------

        else:

            live_class.display_status = 'Completed'

    return render(
        request,
        'app/student/student-live-classes.html',
        {
            'student': student,
            'course': course,
            'live_classes': live_classes,
            'now': now,
        }
    )


# =========================================================
# LIVE CLASS DETAIL
# =========================================================

@login_required
def student_live_class_detail(request, live_class_id):

    # -----------------------------------------------------
    # CHECK STUDENT
    # -----------------------------------------------------

    if not hasattr(request.user, 'student_profile'):

        logout(request)

        return redirect('student_login')

    student = request.user.student_profile

    # -----------------------------------------------------
    # GET LIVE CLASS
    # -----------------------------------------------------

    live_class = get_object_or_404(
        LiveClass.objects.select_related(
            'course',
            'lesson',
            'course__subject',
            'course__grade',
        ),
        id=live_class_id
    )

    course = live_class.course

    # -----------------------------------------------------
    # CHECK COURSE ACCESS
    # -----------------------------------------------------

    has_access = CourseAccess.objects.filter(
        student=student,
        course=course,
        is_active=True
    ).exists()

    if not has_access:

        messages.error(
            request,
            'You do not have access to this live class.'
        )

        return redirect(
            'course_detail',
            course_id=course.id
        )

    # -----------------------------------------------------
    # CURRENT TIME
    # -----------------------------------------------------

    now = timezone.now()

    # -----------------------------------------------------
    # CALCULATE REAL-TIME DISPLAY STATUS
    # -----------------------------------------------------

    if live_class.status == 'Cancelled':

        display_status = 'Cancelled'

    elif now < live_class.scheduled_start:

        display_status = 'Scheduled'

    elif (
        live_class.scheduled_start
        <= now
        <= live_class.scheduled_end
    ):

        display_status = 'Live'

    else:

        display_status = 'Completed'

    # -----------------------------------------------------
    # CHECK WHETHER STUDENT CAN JOIN
    # -----------------------------------------------------

    can_join = (
        display_status == 'Live'
        and bool(live_class.meeting_url)
    )

    # -----------------------------------------------------
    # GET STUDENT ATTENDANCE
    # -----------------------------------------------------

    attendance = Attendance.objects.filter(
        live_class=live_class,
        student=student
    ).first()

    # -----------------------------------------------------
    # RENDER
    # -----------------------------------------------------

    return render(
        request,
        'app/student/student-live-class-detail.html',
        {
            'student': student,
            'live_class': live_class,
            'course': course,
            'attendance': attendance,
            'now': now,
            'display_status': display_status,
            'can_join': can_join,
        }
    )


# =========================================================
# JOIN LIVE CLASS
# =========================================================

@login_required
def join_live_class(request, live_class_id):

    if not hasattr(request.user, 'student_profile'):

        logout(request)

        return redirect('student_login')

    student = request.user.student_profile

    # -----------------------------------------------------
    # GET LIVE CLASS
    # -----------------------------------------------------

    live_class = get_object_or_404(
        LiveClass.objects.select_related(
            'course'
        ),
        id=live_class_id
    )

    course = live_class.course

    # -----------------------------------------------------
    # CHECK COURSE ACCESS
    # -----------------------------------------------------

    has_access = CourseAccess.objects.filter(
        student=student,
        course=course,
        is_active=True
    ).exists()

    if not has_access:

        messages.error(
            request,
            'You do not have access to this live class.'
        )

        return redirect(
            'course_detail',
            course_id=course.id
        )

    # -----------------------------------------------------
    # ADMIN CANCELLATION
    # -----------------------------------------------------

    if live_class.status == 'Cancelled':

        messages.warning(
            request,
            'This live class has been cancelled.'
        )

        return redirect(
            'student_live_class_detail',
            live_class_id=live_class.id
        )

    # -----------------------------------------------------
    # CURRENT TIME
    # -----------------------------------------------------

    now = timezone.now()

    # -----------------------------------------------------
    # CHECK LIVE WINDOW
    # -----------------------------------------------------

    if now < live_class.scheduled_start:

        messages.warning(
            request,
            'This live class has not started yet.'
        )

        return redirect(
            'student_live_class_detail',
            live_class_id=live_class.id
        )

    if now > live_class.scheduled_end:

        messages.warning(
            request,
            'This live class has already ended.'
        )

        return redirect(
            'student_live_class_detail',
            live_class_id=live_class.id
        )

    # -----------------------------------------------------
    # CHECK MEETING URL
    # -----------------------------------------------------

    if not live_class.meeting_url:

        messages.error(
            request,
            'The meeting link is not available yet.'
        )

        return redirect(
            'student_live_class_detail',
            live_class_id=live_class.id
        )

    # -----------------------------------------------------
    # CREATE ATTENDANCE
    # -----------------------------------------------------

    attendance, created = Attendance.objects.get_or_create(
        live_class=live_class,
        student=student
    )

    # -----------------------------------------------------
    # MARK ATTENDANCE
    # -----------------------------------------------------

    if not attendance.attended:

        attendance.attended = True

        attendance.save(
            update_fields=[
                'attended'
            ]
        )

    # -----------------------------------------------------
    # REDIRECT TO MEETING
    # -----------------------------------------------------

    return redirect(
        live_class.meeting_url
    )


# =========================================================
# STUDENT ATTENDANCE
# =========================================================

@login_required
def student_attendance(request):

    if not hasattr(request.user, 'student_profile'):

        logout(request)

        return redirect('student_login')

    student = request.user.student_profile

    attendance_records = Attendance.objects.filter(
        student=student
    ).select_related(
        'live_class',
        'live_class__course',
        'live_class__course__subject',
        'live_class__course__grade',
    ).order_by(
        '-joined_at'
    )

    return render(
        request,
        'app/student/student-attendance.html',
        {
            'student': student,
            'attendance_records': attendance_records,
        }
    )


# =========================================================
# NOTIFICATIONS
# =========================================================


# =========================================================
# NEW COURSE
# =========================================================

def notify_new_course(course):
    """
    Notify:
    1. Students in the course grade
    2. Teachers assigned to the course

    Notification remains active for 7 days.
    """

    expires_at = timezone.now() + timedelta(days=7)

    # -----------------------------------------------------
    # STUDENTS IN THE SAME GRADE
    # -----------------------------------------------------

    students = Student.objects.filter(
        grade=course.grade
    ).select_related(
        'user'
    )

    for student in students:

        Notification.objects.create(
            recipient=student.user,
            notification_type='Course',
            title='New Course Available',
            message=(
                f'{course.title} is now available '
                f'for {course.grade.name}.'
            ),
            link='/student/available-courses/',
            expires_at=expires_at,
        )

    # -----------------------------------------------------
    # ASSIGNED TEACHERS
    # -----------------------------------------------------

    teachers = course.teachers.select_related(
        'user'
    )

    for teacher in teachers:

        Notification.objects.create(
            recipient=teacher.user,
            notification_type='Course',
            title='New Course Assigned',
            message=(
                f'You have been assigned to '
                f'{course.title}.'
            ),
            link=f'/teacher/course/{course.id}/',
            expires_at=expires_at,
        )


# =========================================================
# NEW RESOURCE / DOCUMENT
# =========================================================

def notify_new_resource(resource):
    """
    Notify:
    1. Students who have active access to the course
    2. Teachers assigned to the course

    Notification remains active for 7 days.
    """

    lesson = resource.lesson
    course = lesson.unit.course

    expires_at = timezone.now() + timedelta(days=7)

    # -----------------------------------------------------
    # STUDENTS WITH ACTIVE COURSE ACCESS
    # -----------------------------------------------------

    students = Student.objects.filter(
        course_accesses__course=course,
        course_accesses__is_active=True
    ).select_related(
        'user'
    ).distinct()

    for student in students:

        Notification.objects.create(
            recipient=student.user,
            notification_type='Resource',
            title='New Learning Material',
            message=(
                f'New material "{resource.title}" '
                f'has been added to {lesson.title}.'
            ),
            link=f'/student/courses/{course.id}/',
            expires_at=expires_at,
        )

    # -----------------------------------------------------
    # ASSIGNED TEACHERS
    # -----------------------------------------------------

    teachers = course.teachers.select_related(
        'user'
    )

    for teacher in teachers:

        Notification.objects.create(
            recipient=teacher.user,
            notification_type='Resource',
            title='New Learning Material',
            message=(
                f'New material "{resource.title}" '
                f'has been added to {lesson.title}.'
            ),
            link=f'/teacher/course/{course.id}/',
            expires_at=expires_at,
        )


# =========================================================
# NEW LIVE CLASS
# =========================================================

def notify_new_live_class(live_class):
    """
    Notify:
    1. Students with active access to the course
    2. Teachers assigned to the course

    Notification expires when the live class ends.
    """

    course = live_class.course

    # -----------------------------------------------------
    # NOTIFICATION EXPIRES WHEN CLASS ENDS
    # -----------------------------------------------------

    expires_at = live_class.scheduled_end

    # -----------------------------------------------------
    # STUDENTS WITH ACTIVE COURSE ACCESS
    # -----------------------------------------------------

    students = Student.objects.filter(
        course_accesses__course=course,
        course_accesses__is_active=True
    ).select_related(
        'user'
    ).distinct()

    for student in students:

        Notification.objects.create(
            recipient=student.user,
            notification_type='LiveClass',
            title='New Live Class',
            message=(
                f'Live class "{live_class.title}" '
                f'has been scheduled for '
                f'{live_class.scheduled_start.strftime(
                    "%b %d, %Y - %I:%M %p"
                )}.'
            ),
            link=f'/student/live-class/{live_class.id}/join/',
            expires_at=expires_at,
        )

    # -----------------------------------------------------
    # ASSIGNED TEACHERS
    # -----------------------------------------------------

    teachers = course.teachers.select_related(
        'user'
    )

    for teacher in teachers:

        Notification.objects.create(
            recipient=teacher.user,
            notification_type='LiveClass',
            title='New Live Class',
            message=(
                f'Live class "{live_class.title}" '
                f'has been scheduled for '
                f'{live_class.scheduled_start.strftime(
                    "%b %d, %Y - %I:%M %p"
                )}.'
            ),
            link=f'/teacher/course/{course.id}/',
            expires_at=expires_at,
        )


# =========================================================
# TEACHER CONTRIBUTION APPROVED
# =========================================================

def notify_contribution_approved(contribution):
    """
    Notify the teacher when Admin approves
    their contribution.

    Notification remains active for 7 days.
    """

    teacher = contribution.teacher

    expires_at = timezone.now() + timedelta(days=7)

    Notification.objects.create(
        recipient=teacher.user,
        notification_type='Contribution',
        title='Contribution Approved',
        message=(
            f'Your contribution "{contribution.title}" '
            f'for {contribution.lesson.title} '
            f'has been approved and is now available '
            f'to students.'
        ),
        link=(
            f'/teacher/course/'
            f'{contribution.lesson.unit.course.id}/'
        ),
        expires_at=expires_at,
    )


# =========================================================
# MARK NOTIFICATION AS READ
# =========================================================

@login_required
def notification_mark_read(request, notification_id):

    # -----------------------------------------------------
    # ONLY ALLOW POST REQUEST
    # -----------------------------------------------------

    if request.method != 'POST':

        return JsonResponse(
            {
                'success': False,
                'message': 'Invalid request method.'
            },
            status=405
        )

    # -----------------------------------------------------
    # GET NOTIFICATION
    # ONLY THE LOGGED-IN USER'S NOTIFICATION
    # -----------------------------------------------------

    notification = get_object_or_404(
        Notification,
        id=notification_id,
        recipient=request.user
    )

    # -----------------------------------------------------
    # MARK AS READ
    # -----------------------------------------------------

    notification.is_read = True

    notification.save(
        update_fields=[
            'is_read'
        ]
    )

    # -----------------------------------------------------
    # RETURN SUCCESS
    # -----------------------------------------------------

    return JsonResponse(
        {
            'success': True
        }
    )


# =========================================================
# MARK NOTIFICATION AS READ
# =========================================================

@login_required
def mark_notification_read(request, notification_id):

    # -----------------------------------------------------
    # ONLY POST REQUESTS ARE ALLOWED
    # -----------------------------------------------------

    if request.method != 'POST':

        return JsonResponse(
            {
                'success': False,
                'message': 'Invalid request method.'
            },
            status=405
        )

    # -----------------------------------------------------
    # GET NOTIFICATION
    # -----------------------------------------------------
    # IMPORTANT:
    # Only allow the logged-in user to mark
    # THEIR OWN notification as read.
    # -----------------------------------------------------

    notification = get_object_or_404(
        Notification,
        id=notification_id,
        recipient=request.user
    )

    # -----------------------------------------------------
    # MARK AS READ
    # -----------------------------------------------------

    notification.is_read = True

    notification.save(
        update_fields=[
            'is_read'
        ]
    )

    # -----------------------------------------------------
    # RETURN SUCCESS
    # -----------------------------------------------------

    return JsonResponse(
        {
            'success': True
        }
    )

# =========================================================
# PUBLIC SUBJECT COURSES
# =========================================================
def public_subject_courses(request, subject_id):
    subject = get_object_or_404(Subject, id=subject_id)

    courses = (
        Course.objects
        .filter(
            subject=subject,
            is_active=True,
            curriculum_level__isnull=False,
            curriculum_level__curriculum__isnull=False,
        )
        .select_related(
            'subject',
            'grade',
            'curriculum_level',
            'curriculum_level__curriculum'
        )
        .annotate(
            curriculum_order=Case(
                When(
                    curriculum_level__curriculum__name__iexact='National Curriculum',
                    then=Value(1)
                ),
                When(
                    curriculum_level__curriculum__name__iexact='Pearson Curriculum',
                    then=Value(2)
                ),
                When(
                    curriculum_level__curriculum__name__iexact='Cambridge International',
                    then=Value(3)
                ),
                When(
                    curriculum_level__curriculum__name__iexact='IB Curriculum',
                    then=Value(4)
                ),
                default=Value(99),
                output_field=IntegerField(),
            )
        )
        .order_by(
            'curriculum_order',
            'curriculum_level__order',
            'grade__name',
            'title'
        )
    )

    return render(
        request,
        'app/public-subject-courses.html',
        {
            'subject': subject,
            'courses': courses,
        }
    )


# =========================================================
# PUBLIC COURSES
# =========================================================

def public_courses(request):

    # -----------------------------------------------------
    # GET ALL ACTIVE COURSES
    # -----------------------------------------------------

    courses = (
        Course.objects
        .filter(
            is_active=True,
            curriculum_level__isnull=False,
            curriculum_level__curriculum__isnull=False,
        )
        .select_related(
            'subject',
            'grade',
            'curriculum_level',
            'curriculum_level__curriculum',
        )
        .annotate(
            curriculum_order=Case(
                When(
                    curriculum_level__curriculum__name__iexact='National Curriculum',
                    then=Value(1)
                ),
                When(
                    curriculum_level__curriculum__name__iexact='Pearson Curriculum',
                    then=Value(2)
                ),
                When(
                    curriculum_level__curriculum__name__iexact='Cambridge International',
                    then=Value(3)
                ),
                When(
                    curriculum_level__curriculum__name__iexact='IB Curriculum',
                    then=Value(4)
                ),
                default=Value(99),
                output_field=IntegerField(),
            )
        )
        .order_by(
            'curriculum_order',
            'curriculum_level__order',
            'subject__name',
            'grade__name',
            'title',
        )
    )

    # =====================================================
    # FILTER BY SUBJECT
    # =====================================================

    subject = request.GET.get(
        'subject'
    )

    if subject:

        courses = courses.filter(
            subject__name__iexact=subject
        )

    # =====================================================
    # FILTER BY YEAR / GRADE
    # =====================================================

    year = request.GET.get(
        'year'
    )

    if year:

        year_number = (
            year
            .replace('Year', '')
            .replace('year', '')
            .replace('Grade', '')
            .replace('grade', '')
            .strip()
        )

        courses = courses.filter(
            grade__name__in=[
                f'Year {year_number}',
                f'Year{year_number}',
                f'Grade {year_number}',
                f'Grade{year_number}',
            ]
        )

    # =====================================================
    # RENDER
    # =====================================================

    return render(
        request,
        'app/public-courses.html',
        {
            'courses': courses,
            'selected_subject': subject,
            'selected_year': year,
        }
    )


# =========================================================
# PUBLIC CAMBRIDGE COURSES
# =========================================================

def public_cambridge_courses(request):

    courses = (
        Course.objects
        .filter(
            is_active=True,
            curriculum_level__curriculum__name__iexact='Cambridge International'
        )
        .select_related(
            'subject',
            'grade',
            'curriculum_level',
            'curriculum_level__curriculum'
        )
        .order_by(
            'subject__name',
            'curriculum_level__order',
            'grade__name',
            'title'
        )
    )

    return render(
        request,
        'app/public-cambridge-courses.html',
        {
            'courses': courses,
        }
    )


# =========================================================
# PUBLIC PEARSON COURSES
# =========================================================

def public_pearson_courses(request):

    courses = (
        Course.objects
        .filter(
            is_active=True,
            curriculum_level__curriculum__name__iexact='Pearson Curriculum'
        )
        .select_related(
            'subject',
            'grade',
            'curriculum_level',
            'curriculum_level__curriculum'
        )
        .order_by(
            'subject__name',
            'curriculum_level__order',
            'grade__name',
            'title'
        )
    )

    return render(
        request,
        'app/public-pearson-courses.html',
        {
            'courses': courses,
        }
    )


# =========================================================
# PUBLIC NATIONAL COURSES
# =========================================================

def public_national_courses(request):

    courses = (
        Course.objects
        .filter(
            is_active=True,
            curriculum_level__curriculum__name__iexact='National Curriculum'
        )
        .select_related(
            'subject',
            'grade',
            'curriculum_level',
            'curriculum_level__curriculum'
        )
        .order_by(
            'subject__name',
            'curriculum_level__order',
            'grade__name',
            'title'
        )
    )

    return render(
        request,
        'app/public-national-courses.html',
        {
            'courses': courses,
        }
    )


# =========================================================
# PUBLIC IB COURSES
# =========================================================

def public_ib_courses(request):

    courses = (
        Course.objects
        .filter(
            is_active=True,
            curriculum_level__curriculum__name__iexact='IB Curriculum'
        )
        .select_related(
            'subject',
            'grade',
            'curriculum_level',
            'curriculum_level__curriculum'
        )
        .order_by(
            'subject__name',
            'curriculum_level__order',
            'grade__name',
            'title'
        )
    )

    return render(
        request,
        'app/public-ib-courses.html',
        {
            'courses': courses,
        }
    )
    # =====================================================
    # FILTER BY SUBJECT
    # =====================================================

    subject = request.GET.get(
        'subject'
    )

    if subject:

        courses = courses.filter(
            subject__name__iexact=subject
        )

    # =====================================================
    # FILTER BY YEAR
    # =====================================================

    year = request.GET.get(
        'year'
    )

    if year:

        year_number = (
            year
            .replace('Year', '')
            .replace('year', '')
            .replace('Grade', '')
            .replace('grade', '')
            .strip()
        )

        courses = courses.filter(
            grade__name__in=[
                f'Year {year_number}',
                f'Year{year_number}',
                f'Grade {year_number}',
                f'Grade{year_number}',
            ]
        )

    # =====================================================
    # RENDER
    # =====================================================

    return render(
        request,
        'app/public-courses.html',
        {
            'courses': courses,
            'selected_subject': subject,
            'selected_year': year,
        }
    )


# =========================================================
# PUBLIC COURSE DETAIL
# =========================================================

def public_course_detail(request, course_id):

    course = get_object_or_404(
        Course.objects.select_related(
            'subject',
            'grade'
        ).prefetch_related(
            'units__lessons'
        ),
        id=course_id,
        is_active=True
    )

    return render(
        request,
        'app/public-course-detail.html',
        {
            'course': course,
        }
    )


# =========================================================
# PUBLIC COURSE SEARCH
# =========================================================

def course_search(request):
    query = request.GET.get('q', '').strip()

    courses = Course.objects.filter(
        is_active=True
    ).select_related(
        'subject',
        'grade'
    )

    if query:
        courses = courses.filter(
            Q(title__icontains=query) |
            Q(subject__name__icontains=query) |
            Q(grade__name__icontains=query)
        )

    courses = courses.order_by(
        'grade__name',
        'subject__name',
        'title'
    )

    return render(
        request,
        'app/course-search.html',
        {
            'courses': courses,
            'query': query,
        }
    )


