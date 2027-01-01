from shops.scoping import ScopedReadOnlyViewSet
from .models import AuditLog
from .serializers import AuditLogSerializer


class AuditLogViewSet(ScopedReadOnlyViewSet):
    queryset = AuditLog.objects.all()
    serializer_class = AuditLogSerializer
    read_roles = {'owner', 'head_admin', 'branch_admin'}
