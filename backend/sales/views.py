from django.db.models import Q
from rest_framework import viewsets, permissions
from .models import Sale, SaleItem
from shops.access import roles_by_branch
from .serializers import SaleSerializer, SaleItemSerializer


class SaleViewSet(viewsets.ModelViewSet):
    queryset = Sale.objects.all()
    serializer_class = SaleSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ['get', 'post', 'head', 'options']

    def get_queryset(self):
        roles = roles_by_branch(self.request.user)
        wide = [b for b, r in roles.items() if r - {'cashier'}]
        return Sale.objects.filter(Q(branch__in=wide) | Q(branch__in=roles, cashier=self.request.user)).order_by('-created_at')


class SaleItemViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = SaleItem.objects.all()
    serializer_class = SaleItemSerializer

    def get_queryset(self):
        return SaleItem.objects.filter(sale__branch__in=roles_by_branch(self.request.user))
    permission_classes = [permissions.IsAuthenticated]