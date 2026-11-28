from rest_framework.permissions import BasePermission, SAFE_METHODS
from .models import Branch, UserBranchRole


def get_role(user, branch):
    if branch.chain.owner_id == user.id:
        return 'owner'

    if UserBranchRole.objects.filter(
        user=user, chain=branch.chain, role='head_admin'
    ).exists():
        return 'head_admin'

    return (
        UserBranchRole.objects.filter(user=user, branch=branch)
        .values_list('role', flat=True)
        .first()
    )


class BranchRolePermission(BasePermission):
    read_roles = ()
    write_roles = ()

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False

        if request.method == 'POST':
            try:
                branch = Branch.objects.select_related('chain').filter(
                    pk=request.data.get('branch')
                ).first()
            except (ValueError, TypeError):
                branch = None
            if branch is None:
                return False
            return get_role(request.user, branch) in self.write_roles

        return True

    def has_object_permission(self, request, view, obj):
        roles = self.read_roles if request.method in SAFE_METHODS else self.write_roles
        return get_role(request.user, obj.branch) in roles


class PurchaseOrderPermission(BranchRolePermission):
    read_roles = ('owner', 'head_admin', 'branch_admin', 'manager')
    write_roles = ('branch_admin', 'manager')