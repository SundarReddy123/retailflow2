from rest_framework import serializers
from django.db import transaction
from .models import Sale, SaleItem
from inventory.models import Stock
from shops.access import roles_by_branch


class SaleItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = SaleItem
        fields = ['id', 'product', 'quantity', 'unit_price', 'subtotal']
        read_only_fields = ['subtotal', 'unit_price']


class SaleSerializer(serializers.ModelSerializer):
    items = SaleItemSerializer(many=True)

    class Meta:
        model = Sale
        fields = ['id', 'branch', 'cashier', 'total_amount', 'payment_method', 'created_at', 'items']
        read_only_fields = ['total_amount', 'cashier']

    def validate(self, data):
        user, branch = self.context['request'].user, data['branch']
        if not roles_by_branch(user).get(branch.id, set()) & {'manager', 'cashier'}:
            raise serializers.ValidationError('Only a manager or cashier of this branch can bill.')
        if not data.get('items') or any(i['quantity'] < 1 for i in data['items']):
            raise serializers.ValidationError('Add items with a quantity of at least 1.')
        return data

    def create(self, validated_data):
        items_data = validated_data.pop('items')
        with transaction.atomic():
            sale = Sale.objects.create(cashier=self.context['request'].user, **validated_data)
            total = 0
            for item_data in items_data:
                product = item_data['product']
                stock = Stock.objects.select_for_update().filter(branch=sale.branch, product=product).first()
                if not stock or stock.quantity < item_data['quantity']:
                    raise serializers.ValidationError(f'Not enough stock for {product.name}.')
                item_data['unit_price'] = product.price
                item = SaleItem.objects.create(sale=sale, **item_data)
                total += item.quantity * item.unit_price
            sale.total_amount = total
            sale.save(update_fields=['total_amount'])
        return sale