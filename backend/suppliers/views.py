from rest_framework import viewsets, permissions
from .models import Supplier, PurchaseOrder, PurchaseOrderItem
from .serializers import SupplierSerializer, PurchaseOrderSerializer, PurchaseOrderItemSerializer
from shops.permissions import PurchaseOrderPermission, branches_for_roles
class SupplierViewSet(viewsets.ModelViewSet):
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        branches = branches_for_roles(self.request.user, PurchaseOrderPermission.read_roles)
        return PurchaseOrder.objects.filter(branch__in=branches)
    



class PurchaseOrderViewSet(viewsets.ModelViewSet):
    queryset = PurchaseOrder.objects.all()
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
    serializer_class = PurchaseOrderSerializer
    permission_classes = [PurchaseOrderPermission]

class PurchaseOrderItemViewSet(viewsets.ModelViewSet):
    queryset = PurchaseOrderItem.objects.all()
    serializer_class = PurchaseOrderItemSerializer
    permission_classes = [permissions.IsAuthenticated]