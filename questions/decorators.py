from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

#проверка прав доступа
def doctor_required(view):
    @login_required(login_url="doctor_login")
    @wraps(view)
    def wrapped_view(request, *args, **kwargs):
        if not request.user.groups.filter(name="Doctors").exists():
            raise PermissionDenied

        return view(request, *args, **kwargs)

    return wrapped_view