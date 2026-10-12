from django.db import models
from django.utils import timezone
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):

    email = models.EmailField(
        unique=True
    )

    phone = models.CharField(
        max_length=20,
        unique=True,
        null=True,
        blank=True
    )

    def __str__(self):
        return self.username


# =========================================================
# ACADEMIC STRUCTURE
# =========================================================

class AcademicYear(models.Model):

    name = models.CharField(
        max_length=20,
        unique=True
    )

    is_current = models.BooleanField(
        default=False
    )

    class Meta:
        ordering = ['-name']

    def __str__(self):
        return self.name


class Grade(models.Model):

    name = models.CharField(
        max_length=50
    )

    academic_year = models.ForeignKey(
        AcademicYear,
        on_delete=models.CASCADE,
        related_name='grades'
    )

    class Meta:
        ordering = ['name']

        unique_together = (
            'name',
            'academic_year'
        )

    def __str__(self):
        return self.name


class Subject(models.Model):

    name = models.CharField(
        max_length=100,
        unique=True
    )

    code = models.CharField(
        max_length=20,
        unique=True,
        blank=True,
        null=True
    )

    def __str__(self):
        return self.name

class Curriculum(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(
        max_length=30,
        unique=True,
        blank=True,
        null=True
    )
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

class CurriculumLevel(models.Model):
    curriculum = models.ForeignKey(
        Curriculum,
        on_delete=models.CASCADE,
        related_name='levels'
    )
    name = models.CharField(max_length=100)
    order = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['curriculum', 'order']
        constraints = [
            models.UniqueConstraint(
                fields=['curriculum', 'name'],
                name='unique_curriculum_level'
            )
        ]

    def __str__(self):
        return f'{self.curriculum.name} - {self.name}'


# =========================================================
# STUDENT
# =========================================================

class Student(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='student_profile'
    )

    grade = models.ForeignKey(
        Grade,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='students'
    )

    curriculum_level = models.ForeignKey(
        CurriculumLevel,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='students'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.user.get_full_name() or self.user.username
    
# =========================================================
# STUDENT ACADEMIC YEAR HISTORY
# =========================================================

class StudentAcademicYear(models.Model):

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='academic_records'
    )

    academic_year = models.ForeignKey(
        AcademicYear,
        on_delete=models.CASCADE,
        related_name='student_records'
    )

    grade = models.ForeignKey(
        Grade,
        on_delete=models.PROTECT,
        related_name='student_records'
    )

    is_current = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:

        constraints = [
            models.UniqueConstraint(
                fields=[
                    'student',
                    'academic_year'
                ],
                name='unique_student_academic_year'
            )
        ]

        ordering = [
            '-academic_year__name'
        ]

    def __str__(self):

        return (
            f'{self.student} - '
            f'{self.academic_year} - '
            f'{self.grade}'
        )


# =========================================================
# STUDENT ACADEMIC YEAR PROMOTION
# =========================================================

def promote_student_to_next_grade(
    student,
    new_academic_year
):

    """
    Promote a student to the next grade
    for a new academic year.

    The student's existing account, payments,
    course access, attendance and lesson
    progress are preserved.
    """

    # =====================================================
    # FIND CURRENT ACADEMIC RECORD
    # =====================================================

    current_record = StudentAcademicYear.objects.filter(
        student=student,
        is_current=True
    ).select_related(
        'grade'
    ).first()

    if not current_record:

        raise ValueError(
            f'No current academic record found for {student}.'
        )

    current_grade = current_record.grade

    # =====================================================
    # GRADE ORDER
    # =====================================================

    grade_order = {

        'Grade 5': 1,
        'Grade 6': 2,
        'Grade 7': 3,
        'Grade 8': 4,
        'Grade 9': 5,
        'Grade 10': 6,
        'Grade 11': 7,
        'Grade 12': 8,

    }

    # =====================================================
    # GET CURRENT GRADE NUMBER
    # =====================================================

    current_grade_number = grade_order.get(
        current_grade.name
    )

    if current_grade_number is None:

        raise ValueError(
            f'Unknown grade: {current_grade.name}'
        )

    # =====================================================
    # GRADE 12 CANNOT BE PROMOTED
    # =====================================================

    if current_grade_number >= 8:

        raise ValueError(
            f'{student} is already in Grade 12.'
        )

    # =====================================================
    # DETERMINE NEXT GRADE
    # =====================================================

    next_grade_number = (
        current_grade_number + 1
    )

    next_grade_name = next(
        (
            name
            for name, number
            in grade_order.items()
            if number == next_grade_number
        ),
        None
    )

    if not next_grade_name:

        raise ValueError(
            'Next grade could not be determined.'
        )

    # =====================================================
    # FIND NEXT YEAR'S GRADE
    # =====================================================

    next_grade = Grade.objects.filter(
        name=next_grade_name,
        academic_year=new_academic_year
    ).first()

    if not next_grade:

        raise ValueError(
            f'{next_grade_name} does not exist '
            f'for academic year {new_academic_year}.'
        )

    # =====================================================
    # MAKE PREVIOUS RECORD NOT CURRENT
    # =====================================================

    StudentAcademicYear.objects.filter(
        student=student,
        is_current=True
    ).update(
        is_current=False
    )

    # =====================================================
    # CREATE OR UPDATE NEW ACADEMIC RECORD
    # =====================================================

    new_record, created = (
        StudentAcademicYear.objects.update_or_create(

            student=student,

            academic_year=new_academic_year,

            defaults={
                'grade': next_grade,
                'is_current': True,
            }

        )
    )

    # =====================================================
    # UPDATE STUDENT CURRENT GRADE
    # =====================================================

    student.grade = next_grade

    student.save(
        update_fields=[
            'grade',
            'updated_at'
        ]
    )

    # =====================================================
    # RETURN NEW ACADEMIC RECORD
    # =====================================================

    return new_record


# =========================================================
# TEACHER
# =========================================================

class Teacher(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='teacher_profile'
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):

        return (
            self.user.get_full_name()
            or self.user.username
        )




# =========================================================
# COURSES
# =========================================================

class Course(models.Model):
    title = models.CharField(max_length=200)

    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name='courses'
    )

    grade = models.ForeignKey(
        Grade,
        on_delete=models.CASCADE,
        related_name='courses',
        null=True,
        blank=True
    )

    curriculum_level = models.ForeignKey(
        CurriculumLevel,
        on_delete=models.PROTECT,
        related_name='courses',
        null=True,
        blank=True
    )

    teachers = models.ManyToManyField(
        Teacher,
        related_name='courses',
        blank=True
    )

    description = models.TextField(blank=True)

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    duration_weeks = models.PositiveIntegerField(default=1)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title

class Unit(models.Model):

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='units'
    )

    title = models.CharField(
        max_length=200
    )

    description = models.TextField(
        blank=True
    )

    order = models.PositiveIntegerField(
        default=1
    )

    class Meta:
        ordering = ['order']

    def __str__(self):

        return (
            f'{self.course.title} - {self.title}'
        )


class Lesson(models.Model):

    unit = models.ForeignKey(
        Unit,
        on_delete=models.CASCADE,
        related_name='lessons'
    )

    title = models.CharField(
        max_length=200
    )

    description = models.TextField(
        blank=True
    )

    # =====================================================
    # RECORDED LESSON VIDEO
    # =====================================================

    video_url = models.URLField(
        blank=True,
        null=True
    )

    video_file = models.FileField(
        upload_to='lessons/videos/',
        blank=True,
        null=True
    )

    # =====================================================
    # VIDEO THUMBNAIL
    # =====================================================

    video_thumbnail_url = models.URLField(
        blank=True,
        null=True,
        help_text=(
            'Optional custom thumbnail image URL. '
            'If left empty and the video is from YouTube, '
            'the YouTube thumbnail can be generated automatically.'
        )
    )

    # =====================================================
    # LESSON SETTINGS
    # =====================================================

    order = models.PositiveIntegerField(
        default=1
    )

    duration_minutes = models.PositiveIntegerField(
        default=60
    )

    is_active = models.BooleanField(
        default=True
    )

    class Meta:
        ordering = ['order']

    def __str__(self):

        return (
            f'{self.unit.title} - {self.title}'
        )


# =========================================================
# TEACHER EXTRA NOTES
# =========================================================

class TeacherNote(models.Model):

    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]

    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.CASCADE,
        related_name='notes'
    )

    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name='teacher_notes'
    )

    title = models.CharField(
        max_length=200
    )

    content = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Pending'
    )

    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_teacher_notes'
    )

    reviewed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        ordering = ['-created_at']

    def __str__(self):

        return (
            f'{self.teacher} - '
            f'{self.lesson.title} - '
            f'{self.title}'
        )


# =========================================================
# RESOURCES
# =========================================================

class Resource(models.Model):

    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name='resources'
    )

    title = models.CharField(
        max_length=200
    )

    file = models.FileField(
        upload_to='lessons/resources/',
        blank=True,
        null=True
    )

    url = models.URLField(
        blank=True,
        null=True
    )

    description = models.TextField(
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.title


# =========================================================
# COURSE ACCESS & PAYMENT
# =========================================================

class CourseAccess(models.Model):

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='course_accesses'
    )

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='student_accesses'
    )

    granted_at = models.DateTimeField(
        auto_now_add=True
    )

    expires_at = models.DateTimeField(
        null=True,
        blank=True
    )

    is_active = models.BooleanField(
        default=True
    )

    class Meta:

        constraints = [
            models.UniqueConstraint(
                fields=[
                    'student',
                    'course'
                ],
                name='unique_student_course_access'
            )
        ]

    def __str__(self):

        return (
            f'{self.student} - {self.course}'
        )


class Payment(models.Model):

    PAYMENT_STATUS = [
        ('Pending', 'Pending'),
        ('Paid', 'Paid'),
        ('Failed', 'Failed'),
        ('Cancelled', 'Cancelled'),
    ]

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='payments'
    )

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='payments'
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS,
        default='Pending'
    )

    transaction_id = models.CharField(
        max_length=200,
        blank=True,
        null=True
    )

    paid_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):

        return (
            f'{self.student} - '
            f'{self.course} - '
            f'{self.status}'
        )


# =========================================================
# LIVE CLASSES
# =========================================================

class LiveClass(models.Model):

    STATUS_CHOICES = [
        ('Scheduled', 'Scheduled'),
        ('Live', 'Live'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled'),
    ]

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='live_classes'
    )

    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='live_classes'
    )

    title = models.CharField(
        max_length=200
    )

    scheduled_start = models.DateTimeField()

    scheduled_end = models.DateTimeField()

    meeting_url = models.URLField(
        blank=True,
        null=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Scheduled'
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def current_status(self):

        # -----------------------------------------------------
        # CANCELLED CLASSES STAY CANCELLED
        # -----------------------------------------------------

        if self.status == 'Cancelled':
            return 'Cancelled'

        now = timezone.now()

        # -----------------------------------------------------
        # BEFORE CLASS
        # -----------------------------------------------------

        if now < self.scheduled_start:
            return 'Scheduled'

        # -----------------------------------------------------
        # DURING CLASS
        # -----------------------------------------------------

        if self.scheduled_start <= now <= self.scheduled_end:
            return 'Live'

        # -----------------------------------------------------
        # AFTER CLASS
        # -----------------------------------------------------

        return 'Completed'

    def __str__(self):
        return self.title


class Attendance(models.Model):

    live_class = models.ForeignKey(
        LiveClass,
        on_delete=models.CASCADE,
        related_name='attendance_records'
    )

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='attendance_records'
    )

    joined_at = models.DateTimeField(
        auto_now_add=True
    )

    left_at = models.DateTimeField(
        null=True,
        blank=True
    )

    attended = models.BooleanField(
        default=True
    )

    class Meta:

        constraints = [
            models.UniqueConstraint(
                fields=[
                    'live_class',
                    'student'
                ],
                name='unique_live_class_student'
            )
        ]

    def __str__(self):

        return (
            f'{self.student} - {self.live_class}'
        )


# =========================================================
# LESSON PROGRESS
# =========================================================

class LessonProgress(models.Model):

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='lesson_progress'
    )

    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name='student_progress'
    )

    completed = models.BooleanField(
        default=False
    )

    progress_percent = models.PositiveIntegerField(
        default=0
    )

    last_accessed = models.DateTimeField(
        auto_now=True
    )

    class Meta:

        constraints = [
            models.UniqueConstraint(
                fields=[
                    'student',
                    'lesson'
                ],
                name='unique_student_lesson_progress'
            )
        ]

    def __str__(self):

        return (
            f'{self.student} - {self.lesson}'
        )


# =========================================================
# TEACHER CONTRIBUTIONS
# =========================================================

class TeacherContribution(models.Model):

    CONTRIBUTION_TYPES = [
        ('Note', 'Extra Note'),
        ('Question', 'Practice Question'),
        ('Book', 'Recommended Book'),
        ('Tip', 'Teaching Recommendation / Tip'),
    ]

    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.CASCADE,
        related_name='contributions'
    )

    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name='teacher_contributions'
    )

    contribution_type = models.CharField(
        max_length=20,
        choices=CONTRIBUTION_TYPES
    )

    title = models.CharField(
        max_length=200
    )

    content = models.TextField()

    # Optional link for books or external resources

    resource_url = models.URLField(
        blank=True,
        null=True
    )

    # -----------------------------------------------------
    # ADMIN APPROVAL
    # -----------------------------------------------------

    is_approved = models.BooleanField(
        default=False
    )

    approved_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        ordering = ['-created_at']

    def __str__(self):

        return (
            f'{self.teacher} - '
            f'{self.lesson.title} - '
            f'{self.title}'
        )


# =========================================================
# NOTIFICATIONS
# =========================================================

class Notification(models.Model):

    NOTIFICATION_TYPES = [
        ('Course', 'New Course'),
        ('Resource', 'New Resource'),
        ('LiveClass', 'New Live Class'),
        ('Contribution', 'Contribution Approved'),
    ]

    recipient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='notifications'
    )

    notification_type = models.CharField(
        max_length=20,
        choices=NOTIFICATION_TYPES
    )

    title = models.CharField(
        max_length=200
    )

    message = models.TextField()

    # Optional page the user can open

    link = models.CharField(
        max_length=500,
        blank=True,
        null=True
    )

    is_read = models.BooleanField(
        default=False
    )

    expires_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ['-created_at']

    def __str__(self):

        return (
            f'{self.recipient.username} - '
            f'{self.title}'
        )


# =========================================================
# PUBLIC NOTIFICATIONS
# =========================================================

class PublicNotification(models.Model):

    title = models.CharField(
        max_length=200
    )

    message = models.TextField()

    # Optional page the visitor can open

    link = models.CharField(
        max_length=500,
        blank=True,
        null=True
    )

    is_active = models.BooleanField(
        default=True
    )

    expires_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title