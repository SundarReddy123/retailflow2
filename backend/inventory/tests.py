from rest_framework.test import APITestCase
from accounts.models import User
from shops.models import ShopChain, Branch, UserBranchRole
from .models import Product, Stock


class InventoryPermissionTests(APITestCase):
    def setUp(self):
        owner = User.objects.create_user('o', password='x')
        chain = ShopChain.objects.create(name='C', owner=owner)
        branch = Branch.objects.create(chain=chain, name='B', address='a', phone='1')
        self.users = {}
        for role in ('manager', 'cashier'):
            self.users[role] = User.objects.create_user(role, password='x')
            UserBranchRole.objects.create(user=self.users[role], branch=branch, role=role)
        product = Product.objects.create(chain=chain, name='Tea', barcode='1', price=50)
        stock = Stock.objects.create(branch=branch, product=product, quantity=3)
        self.url = f'/api/inventory/stock/{stock.id}/'

    def change(self, role):
        self.client.force_authenticate(self.users[role])
        return self.client.patch(self.url, {'quantity': 20}).status_code

    def test_manager_can_change_stock(self):
        self.assertEqual(self.change('manager'), 200)

    def test_cashier_can_only_read(self):
        self.assertEqual(self.change('cashier'), 404)
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_outsider_sees_nothing(self):
        self.client.force_authenticate(User.objects.create_user('z', password='x'))
        self.assertEqual(self.client.get('/api/inventory/products/').data, [])
