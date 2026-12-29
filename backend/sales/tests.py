from rest_framework.test import APITestCase
from accounts.models import User
from shops.models import ShopChain, Branch, UserBranchRole
from inventory.models import Product, Stock


class BillingTests(APITestCase):
    def setUp(self):
        owner = User.objects.create_user('o', password='x')
        self.cashier = User.objects.create_user('c', password='x')
        chain = ShopChain.objects.create(name='C', owner=owner)
        self.branch = Branch.objects.create(chain=chain, name='B', address='a', phone='1')
        UserBranchRole.objects.create(user=self.cashier, branch=self.branch, role='cashier')
        self.product = Product.objects.create(chain=chain, name='Tea', barcode='1', price=50)
        self.stock = Stock.objects.create(branch=self.branch, product=self.product, quantity=3)
        self.owner = owner

    def bill(self, user, qty):
        self.client.force_authenticate(user)
        return self.client.post('/api/sales/sales/', {'branch': self.branch.id, 'items': [
            {'product': self.product.id, 'quantity': qty, 'unit_price': 1}]}, format='json')

    def test_price_and_stock_come_from_server(self):
        r = self.bill(self.cashier, 2)
        self.assertEqual((r.status_code, r.data['total_amount']), (201, '100.00'))
        self.stock.refresh_from_db()
        self.assertEqual(self.stock.quantity, 1)

    def test_oversell_and_owner_are_refused(self):
        self.assertEqual(self.bill(self.cashier, 9).status_code, 400)
        self.assertEqual(self.bill(self.owner, 1).status_code, 400)

    def test_me_lists_branches(self):
        self.client.force_authenticate(self.cashier)
        self.assertEqual(self.client.get('/api/accounts/me/').data['branches'][0]['roles'], ['cashier'])
