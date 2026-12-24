from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def doctor_required(view):
    """Проверить авторизацию и группу Doctors. Принадлежность записи проверяет обработчик."""

    @login_required(login_url="doctor_login")
    @wraps(view)
    def wrapped_view(request, *args, **kwargs):
        if not request.user.groups.filter(name="Doctors").exists():
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return wrapped_view
