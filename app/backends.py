from django.contrib.auth import get_user_model
from django.db.models import Q


User = get_user_model()


class EmailUsernamePhoneBackend:

    def authenticate(
        self,
        request,
        username=None,
        password=None,
        **kwargs
    ):
        if not username or not password:
            return None

        try:
            user = User.objects.get(
                Q(username__iexact=username) |
                Q(email__iexact=username) |
                Q(phone=username)
            )
        except User.DoesNotExist:
            return None
        except User.MultipleObjectsReturned:
            return None

        if user.check_password(password) and user.is_active:
            return user

        return None

    def get_user(self, user_id):
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None