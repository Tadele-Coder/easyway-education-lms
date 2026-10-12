from django import forms
from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.db import transaction
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html

from .models import (
    User,
    Student,
    Teacher,
    AcademicYear,
    Grade,
    Curriculum,
    CurriculumLevel,
    Subject,
    Course,
    Unit,
    Lesson,
    Resource,
    CourseAccess,
    Payment,
    LiveClass,
    Attendance,
    LessonProgress,
    TeacherNote,
    TeacherContribution,
    PublicNotification,
    
)


# =========================================================
# USER
# =========================================================

@admin.register(User)
class UserAdmin(BaseUserAdmin):

    list_display = (
        'username',
        'email',
        'phone',
        'first_name',
        'last_name',
        'is_staff',
        'is_active',
    )

    search_fields = (
        'username',
        'email',
        'phone',
        'first_name',
        'last_name',
    )

    list_filter = (
        'is_staff',
        'is_active',
    )

    fieldsets = (
        (
            None,
            {
                'fields': (
                    'username',
                    'password',
                )
            }
        ),
        (
            'Personal Information',
            {
                'fields': (
                    'first_name',
                    'last_name',
                    'email',
                    'phone',
                )
            }
        ),
        (
            'Permissions',
            {
                'fields': (
                    'is_active',
                    'is_staff',
                    'is_superuser',
                    'groups',
                    'user_permissions',
                )
            }
        ),
        (
            'Important Dates',
            {
                'fields': (
                    'last_login',
                    'date_joined',
                )
            }
        ),
    )

    add_fieldsets = (
        (
            None,
            {
                'classes': (
                    'wide',
                ),
                'fields': (
                    'username',
                    'password1',
                    'password2',
                    'first_name',
                    'last_name',
                    'email',
                    'phone',
                    'is_active',
                    'is_staff',
                ),
            },
        ),
    )


# =========================================================
# STUDENT
# =========================================================

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):

    list_display = (
    'id',
    'user',
    'grade',
    'curriculum_level',
    'created_at',
    )

    search_fields = (
        'user__username',
        'user__email',
        'user__phone',
        'user__first_name',
        'user__last_name',
    )

    list_filter = (
    'grade',
    'curriculum_level__curriculum',
    'curriculum_level',
)

# =========================================================
# TEACHER CREATION FORM
# =========================================================

class TeacherCreationForm(forms.ModelForm):

    first_name = forms.CharField(
        max_length=150,
        required=True,
    )

    last_name = forms.CharField(
        max_length=150,
        required=True,
    )

    username = forms.CharField(
        max_length=150,
        required=True,
    )

    email = forms.EmailField(
        required=True,
    )

    phone = forms.CharField(
        max_length=20,
        required=False,
    )

    password = forms.CharField(
        widget=forms.PasswordInput,
        required=True,
    )

    class Meta:
        model = Teacher
        fields = (
            'first_name',
            'last_name',
            'username',
            'email',
            'phone',
            'password',
        )

    def clean_username(self):

        username = self.cleaned_data['username']

        if User.objects.filter(
            username=username
        ).exists():

            raise forms.ValidationError(
                'This username is already in use.'
            )

        return username

    def clean_email(self):

        email = self.cleaned_data['email']

        if User.objects.filter(
            email=email
        ).exists():

            raise forms.ValidationError(
                'This email is already in use.'
            )

        return email

    def clean_phone(self):

        phone = self.cleaned_data['phone']

        if phone and User.objects.filter(
            phone=phone
        ).exists():

            raise forms.ValidationError(
                'This phone number is already in use.'
            )

        return phone

    def save(self, commit=True):

        teacher = super().save(
            commit=False
        )

        user = User(
            username=self.cleaned_data['username'],
            email=self.cleaned_data['email'],
            phone=self.cleaned_data['phone'],
            first_name=self.cleaned_data['first_name'],
            last_name=self.cleaned_data['last_name'],
        )

        user.set_password(
            self.cleaned_data['password']
        )

        user.save()

        teacher.user = user

        if commit:
            teacher.save()

        return teacher



# =========================================================
# TEACHER
# =========================================================

@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'user',
        'teacher_email',
        'teacher_phone',
        'is_active',
        'created_at',
        'updated_at',
    )

    search_fields = (
        'user__username',
        'user__email',
        'user__first_name',
        'user__last_name',
        'user__phone',
    )

    list_filter = (
        'user__is_active',
        'created_at',
    )

    readonly_fields = (
        'created_at',
        'updated_at',
    )

    # -----------------------------------------------------
    # ONLY SHOW USERS WHO ARE NOT ALREADY STUDENTS/TEACHERS
    # -----------------------------------------------------

    def formfield_for_foreignkey(
        self,
        db_field,
        request,
        **kwargs
    ):

        if db_field.name == 'user':

            kwargs['queryset'] = User.objects.filter(
                student_profile__isnull=True,
                teacher_profile__isnull=True,
            ).order_by(
                'username'
            )

        return super().formfield_for_foreignkey(
            db_field,
            request,
            **kwargs
        )

    # -----------------------------------------------------
    # TEACHER EMAIL
    # -----------------------------------------------------

    @admin.display(
        description='Email'
    )
    def teacher_email(self, obj):

        return obj.user.email

    # -----------------------------------------------------
    # TEACHER PHONE
    # -----------------------------------------------------

    @admin.display(
        description='Phone'
    )
    def teacher_phone(self, obj):

        return obj.user.phone or '-'

    # -----------------------------------------------------
    # TEACHER ACTIVE STATUS
    # -----------------------------------------------------

    @admin.display(
        description='Active',
        boolean=True
    )
    def is_active(self, obj):

        return obj.user.is_active




# =========================================================
# ACADEMIC YEAR
# =========================================================

@admin.register(AcademicYear)
class AcademicYearAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'is_current',
    )

    list_filter = (
        'is_current',
    )

    search_fields = (
        'name',
    )


# =========================================================
# CURRICULUM
# =========================================================

@admin.register(Curriculum)
class CurriculumAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'code',
        'is_active',
        'created_at',
    )

    list_filter = (
        'is_active',
    )

    search_fields = (
        'name',
        'code',
        'description',
    )

    readonly_fields = (
        'created_at',
    )

# =========================================================
# CURRICULUM LEVEL
# =========================================================

@admin.register(CurriculumLevel)
class CurriculumLevelAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'curriculum',
        'order',
        'is_active',
    )

    list_filter = (
        'curriculum',
        'is_active',
    )

    search_fields = (
        'name',
        'curriculum__name',
    )

    ordering = (
        'curriculum',
        'order',
    )


# =========================================================
# GRADE
# =========================================================

@admin.register(Grade)
class GradeAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'academic_year',
    )

    list_filter = (
        'academic_year',
    )

    search_fields = (
        'name',
    )


# =========================================================
# SUBJECT
# =========================================================

@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'code',
    )

    search_fields = (
        'name',
        'code',
    )


# =========================================================
# COURSE
# =========================================================

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):

    list_display = (
    'title',
    'subject',
    'grade',
    'curriculum_level',
    'price',
    'duration_weeks',
    'is_active',
    'created_at',
    'assigned_teachers',
    )

    list_filter = (
    'subject',
    'grade',
    'curriculum_level__curriculum',
    'curriculum_level',
    'is_active',
    )

    search_fields = (
        'title',
        'description',
        'teachers__user__username',
        'teachers__user__email',
        'teachers__user__first_name',
        'teachers__user__last_name',
    )

    filter_horizontal = (
        'teachers',
    )

    @admin.display(
        description='Teachers'
    )
    def assigned_teachers(self, obj):

        teachers = obj.teachers.select_related(
            'user'
        )

        names = [
            teacher.user.get_full_name()
            or teacher.user.username
            for teacher in teachers
        ]

        return ', '.join(names) if names else 'No teacher assigned'


# =========================================================
# UNIT
# =========================================================

@admin.register(Unit)
class UnitAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'course',
        'order',
    )

    list_filter = (
        'course',
    )

    search_fields = (
        'title',
        'course__title',
    )


# =========================================================
# LESSON
# =========================================================

@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'unit',
        'order',
        'duration_minutes',
        'has_video',
        'is_active',
    )

    list_filter = (
        'is_active',
        'unit__course',
    )

    search_fields = (
        'title',
        'unit__title',
        'unit__course__title',
    )

    fieldsets = (
        (
            'Lesson Information',
            {
                'fields': (
                    'unit',
                    'title',
                    'description',
                    'order',
                    'duration_minutes',
                    'is_active',
                )
            }
        ),
        (
            'Recorded Lesson',
            {
                'fields': (
                    'video_url',
                    'video_file',
                ),
                'description': (
                    'Add either a video URL or upload a video file.'
                ),
            }
        ),
    )

    def has_video(self, obj):
        return bool(obj.video_url or obj.video_file)

    has_video.boolean = True
    has_video.short_description = 'Video'


# =========================================================
# RESOURCE
# =========================================================

@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'lesson',
        'created_at',
    )

    search_fields = (
        'title',
        'lesson__title',
    )


# =========================================================
# COURSE ACCESS
# =========================================================

@admin.register(CourseAccess)
class CourseAccessAdmin(admin.ModelAdmin):

    list_display = (
        'student',
        'course',
        'granted_at',
        'expires_at',
        'is_active',
    )

    list_filter = (
        'is_active',
        'course',
    )

    search_fields = (
        'student__user__username',
        'student__user__email',
        'student__user__phone',
        'course__title',
    )


# =========================================================
# PAYMENT
# =========================================================

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):

    list_display = (
        'student',
        'course',
        'amount',
        'status',
        'transaction_id',
        'paid_at',
        'created_at',
        'payment_actions',
    )

    list_filter = (
        'status',
        'course',
    )

    search_fields = (
        'student__user__username',
        'student__user__email',
        'student__user__phone',
        'transaction_id',
        'course__title',
    )

    readonly_fields = (
        'paid_at',
        'created_at',
        'payment_actions_detail',
    )

    # =====================================================
    # CUSTOM ADMIN URLS
    # =====================================================

    def get_urls(self):

        urls = super().get_urls()

        custom_urls = [

            path(
                '<int:payment_id>/approve/',
                self.admin_site.admin_view(
                    self.approve_payment
                ),
                name='payment-approve',
            ),

            path(
                '<int:payment_id>/cancel/',
                self.admin_site.admin_view(
                    self.cancel_payment
                ),
                name='payment-cancel',
            ),
        ]

        return custom_urls + urls

    # =====================================================
    # APPROVE PAYMENT
    # =====================================================

    @transaction.atomic
    def approve_payment(self, request, payment_id):

        payment = get_object_or_404(
            Payment.objects.select_related(
                'student',
                'course',
            ),
            id=payment_id,
        )

        # -------------------------------------------------
        # ALREADY PAID
        # -------------------------------------------------

        if payment.status == 'Paid':

            messages.info(
                request,
                'This payment has already been approved.'
            )

            return HttpResponseRedirect(
                reverse(
                    'admin:app_payment_change',
                    args=[payment.id]
                )
            )

        # -------------------------------------------------
        # CANCELLED / FAILED / PENDING
        # CAN BE APPROVED AGAIN
        # -------------------------------------------------

        payment.status = 'Paid'
        payment.paid_at = timezone.now()

        payment.save(
            update_fields=[
                'status',
                'paid_at',
            ]
        )

        # -------------------------------------------------
        # CREATE OR REACTIVATE COURSE ACCESS
        # -------------------------------------------------

        course_access, created = (
            CourseAccess.objects.get_or_create(
                student=payment.student,
                course=payment.course,
                defaults={
                    'is_active': True,
                }
            )
        )

        if not created and not course_access.is_active:

            course_access.is_active = True

            course_access.save(
                update_fields=[
                    'is_active',
                ]
            )

        # -------------------------------------------------
        # SUCCESS MESSAGE
        # -------------------------------------------------

        messages.success(
            request,
            f'Payment approved successfully. '
            f'{payment.student} now has access to '
            f'{payment.course}.'
        )

        return HttpResponseRedirect(
            reverse(
                'admin:app_payment_change',
                args=[payment.id]
            )
        )

    # =====================================================
    # CANCEL PAYMENT
    # =====================================================

    @transaction.atomic
    def cancel_payment(self, request, payment_id):

        payment = get_object_or_404(
            Payment.objects.select_related(
                'student',
                'course',
            ),
            id=payment_id,
        )

        # -------------------------------------------------
        # ALREADY CANCELLED
        # -------------------------------------------------

        if payment.status == 'Cancelled':

            messages.info(
                request,
                'This payment has already been cancelled.'
            )

            return HttpResponseRedirect(
                reverse(
                    'admin:app_payment_change',
                    args=[payment.id]
                )
            )

        # -------------------------------------------------
        # CANCEL PAYMENT
        # -------------------------------------------------

        payment.status = 'Cancelled'
        payment.paid_at = None

        payment.save(
            update_fields=[
                'status',
                'paid_at',
            ]
        )

        # -------------------------------------------------
        # REMOVE COURSE ACCESS
        # -------------------------------------------------

        CourseAccess.objects.filter(
            student=payment.student,
            course=payment.course,
        ).update(
            is_active=False
        )

        # -------------------------------------------------
        # SUCCESS MESSAGE
        # -------------------------------------------------

        messages.success(
            request,
            f'Payment cancelled successfully for '
            f'{payment.student}. '
            f'Course access has been removed.'
        )

        return HttpResponseRedirect(
            reverse(
                'admin:app_payment_change',
                args=[payment.id]
            )
        )

    # =====================================================
    # PAYMENT LIST ACTIONS
    # =====================================================

    @admin.display(
        description='Actions'
    )
    def payment_actions(self, obj):

        # -------------------------------------------------
        # PENDING
        # -------------------------------------------------

        if obj.status == 'Pending':

            approve_url = reverse(
                'admin:payment-approve',
                args=[obj.id]
            )

            cancel_url = reverse(
                'admin:payment-cancel',
                args=[obj.id]
            )

            return format_html(
                '<a href="{}" '
                'style="background:#198754;'
                'color:white;'
                'padding:6px 12px;'
                'border-radius:4px;'
                'margin-right:5px;'
                'text-decoration:none;">'
                '✓ Approve'
                '</a>'

                '<a href="{}" '
                'style="background:#dc3545;'
                'color:white;'
                'padding:6px 12px;'
                'border-radius:4px;'
                'text-decoration:none;">'
                '✗ Cancel'
                '</a>',

                approve_url,
                cancel_url,
            )

        # -------------------------------------------------
        # PAID
        # -------------------------------------------------

        elif obj.status == 'Paid':

            cancel_url = reverse(
                'admin:payment-cancel',
                args=[obj.id]
            )

            return format_html(
                '<span style="color:#198754;'
                'font-weight:bold;'
                'margin-right:10px;">'
                '✓ Approved'
                '</span>'

                '<a href="{}" '
                'style="background:#dc3545;'
                'color:white;'
                'padding:6px 12px;'
                'border-radius:4px;'
                'text-decoration:none;">'
                '✗ Cancel'
                '</a>',

                cancel_url,
            )

        # -------------------------------------------------
        # CANCELLED
        # -------------------------------------------------

        elif obj.status == 'Cancelled':

            return format_html(
                '{}',
                '<span style="color:#dc3545;'
                'font-weight:bold;">'
                '✗ Cancelled'
                '</span>'
            )

        # -------------------------------------------------
        # FAILED
        # -------------------------------------------------

        elif obj.status == 'Failed':

            return format_html(
                '{}',
                '<span style="color:#dc3545;'
                'font-weight:bold;">'
                '✗ Failed'
                '</span>'
            )

        return '-'

    # =====================================================
    # PAYMENT DETAIL ACTIONS
    # =====================================================

    @admin.display(
        description='Payment Actions'
    )
    def payment_actions_detail(self, obj):

        # -------------------------------------------------
        # PENDING
        # -------------------------------------------------

        if obj.status == 'Pending':

            approve_url = reverse(
                'admin:payment-approve',
                args=[obj.id]
            )

            cancel_url = reverse(
                'admin:payment-cancel',
                args=[obj.id]
            )

            return format_html(
                '<a href="{}" '
                'style="background:#198754;'
                'color:white;'
                'padding:10px 20px;'
                'border-radius:5px;'
                'text-decoration:none;'
                'margin-right:10px;">'
                '✓ Approve Payment'
                '</a>'

                '<a href="{}" '
                'style="background:#dc3545;'
                'color:white;'
                'padding:10px 20px;'
                'border-radius:5px;'
                'text-decoration:none;">'
                '✗ Cancel Payment'
                '</a>',

                approve_url,
                cancel_url,
            )

        # -------------------------------------------------
        # PAID
        # -------------------------------------------------

        elif obj.status == 'Paid':

            cancel_url = reverse(
                'admin:payment-cancel',
                args=[obj.id]
            )

            return format_html(
                '<strong style="color:#198754;'
                'margin-right:15px;">'
                '✓ Payment Approved — '
                'Course Access Granted'
                '</strong>'

                '<a href="{}" '
                'style="background:#dc3545;'
                'color:white;'
                'padding:10px 20px;'
                'border-radius:5px;'
                'text-decoration:none;">'
                '✗ Cancel Payment'
                '</a>',

                cancel_url,
            )

        # -------------------------------------------------
        # CANCELLED
        # -------------------------------------------------

        elif obj.status == 'Cancelled':

            return format_html(
                '{}',
                '<strong style="color:#dc3545;">'
                '✗ Payment Cancelled — '
                'Course Access Removed'
                '</strong>'
            )

        # -------------------------------------------------
        # FAILED
        # -------------------------------------------------

        elif obj.status == 'Failed':

            return format_html(
                '{}',
                '<strong style="color:#dc3545;">'
                '✗ Payment Failed'
                '</strong>'
            )

        return '-'


# =========================================================
# LIVE CLASS
# =========================================================

@admin.register(LiveClass)
class LiveClassAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'course',
        'lesson',
        'scheduled_start',
        'scheduled_end',
        'status',
        'meeting_link_status',
    )

    list_filter = (
        'status',
        'course',
    )

    search_fields = (
        'title',
        'course__title',
        'lesson__title',
    )

    list_editable = (
        'status',
    )

    ordering = (
        '-scheduled_start',
    )

    fieldsets = (

        # =====================================================
        # CLASS INFORMATION
        # =====================================================

        (
            'Live Class Information',
            {
                'fields': (
                    'course',
                    'lesson',
                    'title',
                )
            }
        ),

        # =====================================================
        # SCHEDULE
        # =====================================================

        (
            'Class Schedule',
            {
                'fields': (
                    'scheduled_start',
                    'scheduled_end',
                )
            }
        ),

        # =====================================================
        # ONLINE MEETING
        # =====================================================

        (
            'Online Meeting',
            {
                'fields': (
                    'meeting_url',
                ),
                'description': (
                    'Add the meeting link that students will use '
                    'to join the live class.'
                ),
            }
        ),

        # =====================================================
        # STATUS
        # =====================================================

        (
            'Class Status',
            {
                'fields': (
                    'status',
                )
            }
        ),

        # =====================================================
        # SYSTEM INFORMATION
        # =====================================================

        (
            'System Information',
            {
                'fields': (
                    'created_at',
                )
            }
        ),
    )

    readonly_fields = (
        'created_at',
    )

    # =========================================================
    # MEETING LINK STATUS
    # =========================================================

    @admin.display(
        description='Meeting Link',
        boolean=True,
    )
    def meeting_link_status(self, obj):

        return bool(obj.meeting_url)


# =========================================================
# ATTENDANCE
# =========================================================

@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):

    list_display = (
        'live_class',
        'student',
        'joined_at',
        'left_at',
        'attended',
    )

    list_filter = (
        'attended',
        'live_class',
    )

    search_fields = (
        'student__user__username',
        'student__user__email',
        'student__user__phone',
        'live_class__title',
    )


# =========================================================
# LESSON PROGRESS
# =========================================================

@admin.register(LessonProgress)
class LessonProgressAdmin(admin.ModelAdmin):

    list_display = (
        'student',
        'lesson',
        'progress_percent',
        'completed',
        'last_accessed',
    )

    list_filter = (
        'completed',
        'lesson__unit__course',
    )

    search_fields = (
        'student__user__username',
        'student__user__email',
        'student__user__phone',
        'lesson__title',
    )


# =========================================================
# TEACHER NOTES
# =========================================================

@admin.register(TeacherNote)
class TeacherNoteAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'teacher',
        'lesson',
        'status',
        'reviewed_by',
        'reviewed_at',
        'created_at',
    )

    list_filter = (
        'status',
        'teacher',
        'lesson__unit__course',
        'created_at',
        'reviewed_at',
    )

    search_fields = (
        'title',
        'content',
        'teacher__user__username',
        'teacher__user__first_name',
        'teacher__user__last_name',
        'lesson__title',
        'lesson__unit__title',
        'lesson__unit__course__title',
    )

    readonly_fields = (
        'created_at',
        'updated_at',
        'reviewed_at',
    )

    ordering = (
        '-created_at',
    )


@admin.register(TeacherContribution)
class TeacherContributionAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'contribution_type',
        'teacher',
        'lesson',
        'is_approved',
        'created_at',
    )

    list_filter = (
        'contribution_type',
        'is_approved',
        'created_at',
    )

    search_fields = (
        'title',
        'content',
        'teacher__user__username',
        'teacher__user__first_name',
        'teacher__user__last_name',
        'lesson__title',
    )

    list_editable = (
        'is_approved',
    )

    readonly_fields = (
        'created_at',
        'updated_at',
        'approved_at',
    )

# =========================================================
# PUBLIC NOTIFICATIONS
# =========================================================

@admin.register(PublicNotification)
class PublicNotificationAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'is_active',
        'expires_at',
        'created_at',
    )

    list_filter = (
        'is_active',
        'created_at',
    )

    search_fields = (
        'title',
        'message',
    )

    ordering = (
        '-created_at',
    )