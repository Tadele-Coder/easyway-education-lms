from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from .models import (
    Payment,
    CourseAccess,
    Course,
    Resource,
    LiveClass,
    TeacherContribution,
)

from .notifications import (
    notify_new_course,
    notify_new_resource,
    notify_new_live_class,
    notify_contribution_approved,
)


# =========================================================
# PAYMENT → COURSE ACCESS
# =========================================================

@receiver(post_save, sender=Payment)
def synchronize_course_access(sender, instance, **kwargs):

    # =====================================================
    # GET THE LATEST PAYMENT FOR THIS STUDENT + COURSE
    # =====================================================

    latest_payment = Payment.objects.filter(
        student=instance.student,
        course=instance.course
    ).order_by(
        '-created_at',
        '-id'
    ).first()

    if latest_payment is None:
        return

    # =====================================================
    # LATEST PAYMENT IS PAID
    # =====================================================

    if latest_payment.status == 'Paid':

        # Record payment time if it has not already been set
        if latest_payment.paid_at is None:

            Payment.objects.filter(
                pk=latest_payment.pk
            ).update(
                paid_at=timezone.now()
            )

        # Create access or reactivate existing access
        CourseAccess.objects.update_or_create(
            student=latest_payment.student,
            course=latest_payment.course,
            defaults={
                'is_active': True,
            }
        )

    # =====================================================
    # LATEST PAYMENT IS NOT PAID
    # =====================================================

    else:

        CourseAccess.objects.filter(
            student=latest_payment.student,
            course=latest_payment.course
        ).update(
            is_active=False
        )


# =========================================================
# NEW COURSE NOTIFICATION
# =========================================================

@receiver(post_save, sender=Course)
def course_created_notification(
    sender,
    instance,
    created,
    **kwargs
):

    if created:
        notify_new_course(instance)


# =========================================================
# NEW RESOURCE / MATERIAL NOTIFICATION
# =========================================================

@receiver(post_save, sender=Resource)
def resource_created_notification(
    sender,
    instance,
    created,
    **kwargs
):

    if created:
        notify_new_resource(instance)


# =========================================================
# NEW LIVE CLASS NOTIFICATION
# =========================================================

@receiver(post_save, sender=LiveClass)
def live_class_created_notification(
    sender,
    instance,
    created,
    **kwargs
):

    if created:
        notify_new_live_class(instance)


# =========================================================
# TEACHER CONTRIBUTION APPROVAL NOTIFICATION
# =========================================================

@receiver(post_save, sender=TeacherContribution)
def contribution_approved_notification(
    sender,
    instance,
    created,
    **kwargs
):

    # New contributions are not approved automatically.
    if created:
        return

    # Only notify when the contribution is approved.
    if instance.is_approved:

        # Prevent duplicate notification when the admin
        # saves the same approved contribution again.
        from .models import Notification

        already_notified = Notification.objects.filter(
            recipient=instance.teacher.user,
            notification_type='Contribution',
            title='Contribution Approved',
            message__contains=instance.title,
        ).exists()

        if not already_notified:
            notify_contribution_approved(instance)