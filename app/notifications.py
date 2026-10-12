from datetime import timedelta

from django.utils import timezone

from .models import (
    Notification,
    Student,
    Teacher,
)


# =========================================================
# NEW COURSE
# =========================================================

def notify_new_course(course):
    """
    Notify:
    1. Students in the course grade
    2. Teachers assigned to the course
    """

    # -----------------------------------------------------
    # STUDENTS IN THE SAME GRADE
    # -----------------------------------------------------

    students = Student.objects.filter(
        grade=course.grade
    ).select_related('user')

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
        )

    # -----------------------------------------------------
    # ASSIGNED TEACHERS
    # -----------------------------------------------------

    teachers = course.teachers.select_related('user')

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
        )


# =========================================================
# NEW RESOURCE
# =========================================================

def notify_new_resource(resource):
    """
    Notify students with active course access
    and teachers assigned to the course.
    """

    lesson = resource.lesson
    course = lesson.unit.course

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
        )

    # -----------------------------------------------------
    # ASSIGNED TEACHERS
    # -----------------------------------------------------

    teachers = course.teachers.select_related('user')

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
        )


# =========================================================
# NEW LIVE CLASS
# =========================================================

def notify_new_live_class(live_class):
    """
    Notify students with active course access
    and assigned teachers.
    """

    course = live_class.course

    # -----------------------------------------------------
    # STUDENTS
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
                f'{live_class.scheduled_start.strftime("%b %d, %Y - %I:%M %p")}.'
            ),
            link=f'/student/live-class/{live_class.id}/join/',
        )

    # -----------------------------------------------------
    # TEACHERS
    # -----------------------------------------------------

    teachers = course.teachers.select_related('user')

    for teacher in teachers:

        Notification.objects.create(
            recipient=teacher.user,
            notification_type='LiveClass',
            title='New Live Class',
            message=(
                f'Live class "{live_class.title}" '
                f'has been scheduled for '
                f'{live_class.scheduled_start.strftime("%b %d, %Y - %I:%M %p")}.'
            ),
            link=f'/teacher/course/{course.id}/',
        )


# =========================================================
# TEACHER CONTRIBUTION APPROVED
# =========================================================

def notify_contribution_approved(contribution):
    """
    Notify the teacher when Admin approves
    their contribution.
    """

    teacher = contribution.teacher

    Notification.objects.create(
        recipient=teacher.user,
        notification_type='Contribution',
        title='Contribution Approved',
        message=(
            f'Your contribution "{contribution.title}" '
            f'for {contribution.lesson.title} '
            f'has been approved and is now available to students.'
        ),
        link=f'/teacher/course/{contribution.lesson.unit.course.id}/',
    )