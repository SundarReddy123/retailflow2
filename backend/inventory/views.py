from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import SAFE_METHODS
from shops.access import roles_by_branch
from shops.models import Branch
from .models import Category, Product, Stock
from .serializers import CategorySerializer, ProductSerializer, StockSerializer

WRITE_ROLES = {'branch_admin', 'manager'}


class ScopedViewSet(viewsets.ModelViewSet):
    scope = 'chain'

    def allowed_ids(self, write):
        roles = roles_by_branch(self.request.user)
        branches = {b for b, r in roles.items() if not write or r & WRITE_ROLES}
        if self.scope == 'branch':
            return branches
        return set(Branch.objects.filter(id__in=branches).values_list('chain_id', flat=True))

    def get_queryset(self):
        write = self.request.method not in SAFE_METHODS
        ids = self.allowed_ids(write)
        return super().get_queryset().filter(**{f'{self.scope}_id__in': ids})

    def save_checked(self, serializer):
        data = serializer.validated_data

        def value(name):
            return data.get(name, getattr(serializer.instance, name, None))

        target = value(self.scope)
        if target.id not in self.allowed_ids(write=True):
            raise PermissionDenied('Your role cannot change inventory here.')
        related = value('product' if self.scope == 'branch' else 'category') if self.queryset.model is not Category else None
        chain_id = target.chain_id if self.scope == 'branch' else target.id
        if related and related.chain_id != chain_id:
            raise PermissionDenied('That item belongs to another chain.')
        serializer.save()

    perform_create = perform_update = save_checked


class CategoryViewSet(ScopedViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer


class ProductViewSet(ScopedViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer


class StockViewSet(ScopedViewSet):
    scope = 'branch'
    queryset = Stock.objects.all()
    serializer_class = StockSerializer
