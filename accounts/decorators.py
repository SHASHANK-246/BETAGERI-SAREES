from functools import wraps
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from sellers.models import SellerProfile


def role_required(*allowed_roles):
    def decorator(view_func):

        @login_required
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):

            # Check user role
            if request.user.role not in allowed_roles:
                raise PermissionDenied

            # Additional verification for sellers
            if request.user.role == "SELLER" and "SELLER" in allowed_roles:

                try:
                    seller_profile = request.user.seller_profile
                except SellerProfile.DoesNotExist:
                    raise PermissionDenied

                if not seller_profile.is_verified or seller_profile.is_rejected:
                    raise PermissionDenied

            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator