from django.urls import path
from django.contrib.auth import views as auth_views

from . import views


urlpatterns = [

    # =========================================================
    # HOME
    # =========================================================

    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("contact/", views.contact, name="contact"),
    path("pearson/", views.pearson, name="pearson"),
    path("cambridge/", views.cambridge, name="cambridge"),
    path("ib/", views.ib, name="ib"),
    path("national/", views.national, name= "national"),
    path("international-exam/", views.international_exam, name="international_exam"),
    path("national-exam/", views.national_exam, name="national_exam"),



    # =========================================================
    # STUDENT REGISTRATION
    # =========================================================


    path('courses/subject/<int:subject_id>/', views.public_subject_courses, name='public_subject_courses'),
    path('courses/', views.public_courses, name='public_courses'),
    path('courses/cambridge/', views.public_cambridge_courses, name='public_cambridge_courses'),
    path('courses/pearson/', views.public_pearson_courses, name='public_pearson_courses'),

    path('courses/national/', views.public_national_courses, name='public_national_courses' ),

    path('courses/ib/', views.public_ib_courses, name='public_ib_courses'),
    path('courses/<int:course_id>/', views.public_course_detail, name='public_course_detail'),
    path('search/', views.course_search, name='course_search'),

    path('register/', views.student_register, name='student_register'),

    # =========================================================
    # STUDENT LOGIN
    # =========================================================

    path(
        'login/',
        views.student_login,
        name='student_login'
    ),


    path(
        'teacher/login/',
        views.teacher_login,
        name='teacher_login'
    ),

    
    path(
        'teacher/',
        views.teacher_home,
        name='teacher_home'
    ),

    path(
    'teacher/course/<int:course_id>/',
    views.teacher_course_detail,
    name='teacher_course_detail',
    ),

    path(
    'teacher/lesson/<int:lesson_id>/add-note/',
    views.teacher_add_note,
    name='teacher_add_note'
    ),

    path(
    "teacher/live-class/<int:live_class_id>/join/",
    views.teacher_join_live_class,
    name="teacher_join_live_class",
    ),

    path(
    'notifications/<int:notification_id>/read/',
    views.mark_notification_read,
    name='mark_notification_read'
    ),

        
    path(
        'teacher/logout/',
        views.teacher_logout,
        name='teacher_logout'
    ),







    # =========================================================
    # STUDENT HOME
    # =========================================================

    path(
        'student/',
        views.student_home,
        name='student_home'
    ),

    # =========================================================
    # STUDENT LOGOUT
    # =========================================================

    path(
        'logout/',
        views.student_logout,
        name='student_logout'
    ),

    # =========================================================
    # STUDENT COURSES
    # =========================================================

    path(
        'student/courses/',
        views.student_courses,
        name='student_courses'
    ),

    # =========================================================
    # AVAILABLE COURSES
    # =========================================================

    path(
        'student/available-courses/',
        views.available_courses,
        name='available_courses'
    ),

    # =========================================================
    # COURSE DETAIL
    # =========================================================

    path(
        'student/course/<int:course_id>/',
        views.course_detail,
        name='course_detail'
    ),

    # =========================================================
    # COURSE PAYMENT
    # =========================================================

    path(
        'student/course/<int:course_id>/payment/',
        views.course_payment,
        name='course_payment'
    ),

    # =========================================================
    # PAYMENT STATUS
    # =========================================================

    path(
        'student/payment-status/',
        views.student_payment_status,
        name='student_payment_status'
    ),

    # =========================================================
    # ACTIVE STUDENT COURSE
    # =========================================================

    path(
        'student/courses/<int:course_id>/',
        views.student_course_detail,
        name='student_course_detail'
    ),

    # =========================================================
    # STUDENT LESSON
    # =========================================================

    path(
        'student/lesson/<int:lesson_id>/',
        views.student_lesson_detail,
        name='student_lesson_detail'
    ),

    # =========================================================
    # MARK LESSON COMPLETE
    # =========================================================

    path(
        'student/lesson/<int:lesson_id>/complete/',
        views.mark_lesson_complete,
        name='mark_lesson_complete'
    ),

    # =========================================================
    # LIVE CLASS LIST
    # =========================================================

    path(
        'student/courses/<int:course_id>/live-classes/',
        views.student_live_classes,
        name='student_live_classes'
    ),

    # =========================================================
    # LIVE CLASS DETAIL
    # =========================================================

    path(
        'student/live-class/<int:live_class_id>/',
        views.student_live_class_detail,
        name='student_live_class_detail'
    ),
        # =========================================================
    # STUDENT ATTENDANCE
    # =========================================================

    path(
        'student/attendance/',
        views.student_attendance,
        name='student_attendance'
    ),

    # =========================================================
    # JOIN LIVE CLASS
    # =========================================================

    path(
        'student/live-class/<int:live_class_id>/join/',
        views.join_live_class,
        name='join_live_class'
    ),

    # =========================================================
    # PASSWORD RESET
    # =========================================================

    path(
        'password-reset/',
        auth_views.PasswordResetView.as_view(
            template_name='app/student/password-reset.html',
            email_template_name='app/student/password-reset-email.txt',
            subject_template_name='app/student/password-reset-subject.txt',
            success_url='/password-reset/done/'
        ),
        name='password_reset'
    ),

    # =========================================================
    # PASSWORD RESET - EMAIL SENT
    # =========================================================

    path(
        'password-reset/done/',
        auth_views.PasswordResetDoneView.as_view(
            template_name='app/student/password-reset-done.html'
        ),
        name='password_reset_done'
    ),

    # =========================================================
    # PASSWORD RESET - CONFIRM NEW PASSWORD
    # =========================================================

    path(
        'password-reset/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(
            template_name='app/student/password-reset-confirm.html',
            success_url='/password-reset/complete/'
        ),
        name='password_reset_confirm'
    ),

    # =========================================================
    # PASSWORD RESET - COMPLETE
    # =========================================================

    path(
        'password-reset/complete/',
        auth_views.PasswordResetCompleteView.as_view(
            template_name='app/student/password-reset-complete.html'
        ),
        name='password_reset_complete'
    ),

]