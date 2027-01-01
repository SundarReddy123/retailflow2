from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated, SAFE_METHODS
from .access import roles_by_branch
from .models import Branch

STAFF = {'manager', 'branch_admin'}
VIEWERS = STAFF | {'owner', 'head_admin'}


class ScopedMixin:
    """Limits rows and writes to the branches (or chains) where the user has the right role."""
    permission_classes = [IsAuthenticated]
    read_roles = VIEWERS
    write_roles = STAFF
    path = 'branch_id'       # ORM lookup from this model to its branch or chain
    by_chain = False

    def allowed_ids(self, roles_needed):
        ids = {b for b, r in roles_by_branch(self.request.user).items() if r & roles_needed}
        if self.by_chain:
            return set(Branch.objects.filter(id__in=ids).values_list('chain_id', flat=True))
        return ids

    def get_queryset(self):
        roles = self.read_roles if self.request.method in SAFE_METHODS else self.write_roles
        return super().get_queryset().filter(**{self.path + '__in': self.allowed_ids(roles)})

    def target(self, value):
        """Return (branch or chain id being written to, chain ids that must match)."""
        raise NotImplementedError

    def save_checked(self, serializer, **extra):
        data = serializer.validated_data

        def value(name):
            return data.get(name, getattr(serializer.instance, name, None))

        scope_id, chains = self.target(value)
        if scope_id not in self.allowed_ids(self.write_roles):
            raise PermissionDenied('Your role cannot make this change here.')
        if len({c for c in chains if c}) > 1:
            raise PermissionDenied('Those records belong to different chains.')
        serializer.save(**extra)

    def perform_create(self, serializer):
        self.save_checked(serializer)

    def perform_update(self, serializer):
        self.save_checked(serializer)


class ScopedViewSet(ScopedMixin, viewsets.ModelViewSet):
    pass


class ScopedReadOnlyViewSet(ScopedMixin, viewsets.ReadOnlyModelViewSet):
    pass
