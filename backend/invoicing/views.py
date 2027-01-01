from shops.scoping import ScopedReadOnlyViewSet, VIEWERS
from .models import Invoice
from .serializers import InvoiceSerializer


class InvoiceViewSet(ScopedReadOnlyViewSet):
    queryset = Invoice.objects.all()
    serializer_class = InvoiceSerializer
    read_roles = VIEWERS
    path = 'sale__branch_id'
