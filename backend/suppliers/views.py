from rest_framework.exceptions import PermissionDenied, ValidationError
from shops.scoping import ScopedViewSet
from .models import Supplier, PurchaseOrder, PurchaseOrderItem
from .serializers import SupplierSerializer, PurchaseOrderSerializer, PurchaseOrderItemSerializer

# allowed status changes; approving and cancelling need a Branch Admin
MOVES = {('pending', 'approved'), ('pending', 'cancelled'), ('approved', 'cancelled'), ('approved', 'received')}


class SupplierViewSet(ScopedViewSet):
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer
    path, by_chain = 'chain_id', True

    def target(self, value):
        return value('chain').id, []


class PurchaseOrderViewSet(ScopedViewSet):
    queryset = PurchaseOrder.objects.all()
    serializer_class = PurchaseOrderSerializer

    def target(self, value):
        branch = value('branch')
        return branch.id, [branch.chain_id, value('supplier').chain_id]

    def perform_create(self, serializer):
        if serializer.validated_data.get('status', 'pending') != 'pending':
            raise ValidationError('A new order starts as pending.')
        self.save_checked(serializer, created_by=self.request.user)

    def perform_update(self, serializer):
        order, data = serializer.instance, serializer.validated_data
        new = data.get('status', order.status)
        if order.status != 'pending' and any(data.get(f, getattr(order, f)) != getattr(order, f) for f in ('branch', 'supplier')):
            raise ValidationError('Only a pending order can be edited.')
        if new != order.status:
            if (order.status, new) not in MOVES:
                raise ValidationError(f'An order cannot go from {order.status} to {new}.')
            if new != 'received' and order.branch_id not in self.allowed_ids({'branch_admin'}):
                raise PermissionDenied('Only a Branch Admin can approve or cancel.')
        self.save_checked(serializer)

    def perform_destroy(self, order):
        if order.status != 'pending':
            raise ValidationError('Only a pending order can be deleted.')
        order.delete()


class PurchaseOrderItemViewSet(ScopedViewSet):
    queryset = PurchaseOrderItem.objects.all()
    serializer_class = PurchaseOrderItemSerializer
    path = 'purchase_order__branch_id'

    def target(self, value):
        order = value('purchase_order')
        return order.branch_id, [order.branch.chain_id, value('product').chain_id]

    def perform_create(self, serializer):
        self.require_pending(serializer.validated_data['purchase_order'])
        self.save_checked(serializer)

    def perform_update(self, serializer):
        item, data = serializer.instance, serializer.validated_data
        if set(data) - {'quantity_received'}:
            self.require_pending(item.purchase_order)
            self.require_pending(data.get('purchase_order', item.purchase_order))
        self.save_checked(serializer)

    def perform_destroy(self, item):
        self.require_pending(item.purchase_order)
        item.delete()

    def require_pending(self, order):
        if order.status != 'pending':
            raise ValidationError('Only a pending order can be edited.')
