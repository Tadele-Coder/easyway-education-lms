from django.db.models import Case, When, Value, IntegerField
from .models import Subject


def public_courses(request):
    """
    Provide active subjects for the public Courses navbar.
    """

    subjects = (
        Subject.objects
        .filter(
            courses__is_active=True
        )
        .distinct()
        .annotate(
            navbar_order=Case(
                When(name__iexact='Mathematics', then=Value(1)),
                When(name__iexact='English', then=Value(2)),
                When(name__iexact='Physics', then=Value(3)),
                When(name__iexact='Chemistry', then=Value(4)),
                When(name__iexact='Biology', then=Value(5)),
                When(name__iexact='Computer Science & ICT', then=Value(6)),
                default=Value(99),
                output_field=IntegerField(),
            )
        )
        .order_by('navbar_order', 'name')
    )

    return {
        'public_nav_subjects': subjects,
    }