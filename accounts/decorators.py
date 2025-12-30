from functools import wraps

from django.http import HttpResponseForbidden


def role_required(*roles):
    """
    Require an authenticated user with one of the specified roles.
    Usage: @role_required(User.Role.PUBLISHER)
    """

    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            user = request.user
            if not user.is_authenticated:
                # Let Django's login_required handle redirects if combined, but be safe.
                return HttpResponseForbidden("Authentication required.")
            if getattr(user, 'role', None) not in roles:
                return HttpResponseForbidden("You do not have permission to access this page.")
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator


