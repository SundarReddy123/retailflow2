from rest_framework.test import APITestCase
from accounts.models import User
from shops.models import ShopChain, Branch, UserBranchRole
from .models import Supplier, PurchaseOrder


class PurchasePermissionTests(APITestCase):
    def setUp(self):
        owner = User.objects.create_user('o', password='x')
        chain = ShopChain.objects.create(name='C', owner=owner)
        branch = Branch.objects.create(chain=chain, name='B', address='a', phone='1')
        self.users = {}
        for role in ('branch_admin', 'manager', 'cashier'):
            self.users[role] = User.objects.create_user(role, password='x')
            UserBranchRole.objects.create(user=self.users[role], branch=branch, role=role)
        supplier = Supplier.objects.create(chain=chain, name='S')
        self.order = PurchaseOrder.objects.create(branch=branch, supplier=supplier)

    def get(self, role, url):
        self.client.force_authenticate(self.users[role])
        return self.client.get(url)

    def approve(self, role):
        self.client.force_authenticate(self.users[role])
        return self.client.patch(f'/api/suppliers/purchase-orders/{self.order.id}/', {'status': 'approved'}).status_code

    def test_only_branch_admin_approves(self):
        self.assertEqual(self.approve('manager'), 403)
        self.assertEqual(self.approve('branch_admin'), 200)

    def test_cashier_sees_no_suppliers(self):
        self.assertEqual(self.get('cashier', '/api/suppliers/suppliers/').data, [])
        self.assertEqual(len(self.get('manager', '/api/suppliers/suppliers/').data), 1)
