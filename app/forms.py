from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import (
    Student,
    Grade,
    Teacher,
    Unit,
    TeacherNote,
    TeacherContribution,
    StudentAcademicYear,
    AcademicYear,
)


User = get_user_model()


# =========================================================
# STUDENT REGISTRATION FORM
# =========================================================

class StudentRegistrationForm(UserCreationForm):

    first_name = forms.CharField(
        max_length=150,
        required=True
    )

    last_name = forms.CharField(
        max_length=150,
        required=True
    )

    email = forms.EmailField(
        required=True
    )

    phone = forms.CharField(
        max_length=20,
        required=True
    )

    grade = forms.ModelChoiceField(
        queryset=Grade.objects.all(),
        required=True,
        label="Level",
        empty_label="Select your level"
    )

    class Meta:

        model = User

        fields = [
            'first_name',
            'last_name',
            'username',
            'email',
            'phone',
            'grade',
            'password1',
            'password2',
        ]

    # =====================================================
    # GRADE ORDER
    # =====================================================

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        grades = list(
            Grade.objects.all()
        )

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

        grades.sort(
            key=lambda grade: grade_order.get(
                grade.name,
                999
            )
        )

        self.fields['grade'].choices = [
            ('', 'Select your level')
        ] + [
            (
                grade.pk,
                grade.name
            )
            for grade in grades
        ]

    # =====================================================
    # EMAIL VALIDATION
    # =====================================================

    def clean_email(self):

        email = self.cleaned_data['email'].lower()

        if User.objects.filter(
            email__iexact=email
        ).exists():

            raise forms.ValidationError(
                'This email is already registered.'
            )

        return email

    # =====================================================
    # PHONE VALIDATION
    # =====================================================

    def clean_phone(self):

        phone = self.cleaned_data['phone'].strip()

        if User.objects.filter(
            phone=phone
        ).exists():

            raise forms.ValidationError(
                'This phone number is already registered.'
            )

        return phone

    # =====================================================
    # SAVE STUDENT
    # =====================================================

    def save(self, commit=True):

        user = super().save(
            commit=False
        )

        user.first_name = self.cleaned_data[
            'first_name'
        ]

        user.last_name = self.cleaned_data[
            'last_name'
        ]

        user.email = self.cleaned_data[
            'email'
        ].lower()

        user.phone = self.cleaned_data[
            'phone'
        ]

        if commit:

            # ---------------------------------------------
            # SAVE USER
            # ---------------------------------------------

            user.save()

            # ---------------------------------------------
            # SELECTED GRADE
            # ---------------------------------------------

            grade = self.cleaned_data[
                'grade'
            ]

            # ---------------------------------------------
            # CURRENT ACADEMIC YEAR
            # ---------------------------------------------

            academic_year = AcademicYear.objects.filter(
                is_current=True
            ).first()

            # ---------------------------------------------
            # CREATE STUDENT
            # ---------------------------------------------

            student = Student.objects.create(
                user=user,
                grade=grade
            )

            # ---------------------------------------------
            # CREATE ACADEMIC YEAR RECORD
            # ---------------------------------------------

            if academic_year:

                StudentAcademicYear.objects.create(
                    student=student,
                    academic_year=academic_year,
                    grade=grade,
                    is_current=True
                )

        return user

class StudentLoginForm(forms.Form):

    identifier = forms.CharField(
        label='Email, Username or Phone',
        max_length=254
    )

    password = forms.CharField(
        widget=forms.PasswordInput
    )



# =========================================================
# TEACHER LOGIN
# =========================================================

class TeacherLoginForm(forms.Form):

    identifier = forms.CharField(
        label='Email, Username or Phone',
        max_length=254
    )

    password = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(
            attrs={
                'class': 'form-control teacher-password-input',
                
                'id': 'teacherPassword',
            }
        )
    )



# =========================================================
# TEACHER UNIT FORM
# =========================================================

class TeacherUnitForm(forms.ModelForm):

    class Meta:
        model = Unit

        fields = [
            'title',
            'description',
            'order',
        ]

        widgets = {
            'title': forms.TextInput(
                attrs={
                    'class': 'teacher-form-control',
                    'placeholder': 'Enter unit title',
                }
            ),

            'description': forms.Textarea(
                attrs={
                    'class': 'teacher-form-control',
                    'placeholder': 'Enter unit description (optional)',
                    'rows': 5,
                }
            ),

            'order': forms.NumberInput(
                attrs={
                    'class': 'teacher-form-control',
                    'min': 1,
                }
            ),
        }


class TeacherNoteForm(forms.ModelForm):

    class Meta:
        model = TeacherNote
        fields = [
            'title',
            'content',
        ]

        widgets = {
            'title': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Enter note title',
                }
            ),

            'content': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 8,
                    'placeholder': 'Write your extra note here...',
                }
            ),
        }

# =========================================================
# TEACHER CONTRIBUTION FORM
# =========================================================

class TeacherContributionForm(forms.ModelForm):

    class Meta:

        model = TeacherContribution

        fields = [
            'contribution_type',
            'title',
            'content',
            'resource_url',
        ]

        widgets = {

            'contribution_type': forms.Select(
                attrs={
                    'class': 'form-control'
                }
            ),

            'title': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Enter a title'
                }
            ),

            'content': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 8,
                    'placeholder': (
                        'Write your teaching contribution here...'
                    )
                }
            ),

            'resource_url': forms.URLInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': (
                        'Optional URL'
                    )
                }
            ),
        }

    def clean_title(self):

        title = self.cleaned_data.get('title')

        if title:
            title = title.strip()

        return title

    def clean_content(self):

        content = self.cleaned_data.get('content')

        if content:
            content = content.strip()

        return content