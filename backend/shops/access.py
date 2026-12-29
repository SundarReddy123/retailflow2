from .models import Branch

def roles_by_branch(user):
    """{branch_id: {roles}} for this user, including chain-wide roles."""
    out = {}
    for b in Branch.objects.filter(chain__owner=user):
        out.setdefault(b.id, set()).add('owner')
    for r in user.branch_roles.all():
        ids = [r.branch_id] if r.branch_id else Branch.objects.filter(chain_id=r.chain_id).values_list('id', flat=True)
        for i in ids:
            out.setdefault(i, set()).add(r.role)
    return out
