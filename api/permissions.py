from rest_framework.permissions import BasePermission

from .models import Company


class IsAdminUser(BasePermission):
    """Allows only users whose Company role is ADMIN (not is_staff/is_superuser)."""

    message = "Admin role required."

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False  # DRF turns this into 401
        company = getattr(request.user, "company", None)
        return company is not None and company.role == Company.Role.ADMIN
