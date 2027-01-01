from rest_framework.test import APITestCase
from accounts.models import User
from inventory.models import Product, Stock
from suppliers.models import Supplier, PurchaseOrder, PurchaseOrderItem
from .models import ShopChain, Branch, UserBranchRole


class FlowTests(APITestCase):
    def setUp(self):
        owner = User.objects.create_user('o', password='x')
        chain = ShopChain.objects.create(name='C', owner=owner)
        self.branch = Branch.objects.create(chain=chain, name='B', address='a', phone='1')
        self.users = {}
        for role in ('branch_admin', 'manager', 'cashier'):
            self.users[role] = User.objects.create_user(role, password='x')
            UserBranchRole.objects.create(user=self.users[role], branch=self.branch, role=role)
        self.product = Product.objects.create(chain=chain, name='Tea', barcode='1', price=50)
        supplier = Supplier.objects.create(chain=chain, name='S')
        self.order = PurchaseOrder.objects.create(branch=self.branch, supplier=supplier, status='approved')
        PurchaseOrderItem.objects.create(purchase_order=self.order, product=self.product,
                                         quantity_ordered=10, unit_price=30)

    def test_receive_bill_invoice_summary(self):
        self.client.force_authenticate(self.users['manager'])
        url = f'/api/suppliers/purchase-orders/{self.order.id}/'
        self.assertEqual(self.client.patch(url, {'status': 'received'}).status_code, 200)
        self.client.patch(url, {'status': 'received'})
        self.assertEqual(Stock.objects.get(product=self.product).quantity, 10)
        sale = self.client.post('/api/sales/sales/', {'branch': self.branch.id, 'items': [
            {'product': self.product.id, 'quantity': 2}]}, format='json')
        self.assertEqual(sale.status_code, 201)
        pdf = self.client.get(f"/api/sales/sales/{sale.data['id']}/invoice/")
        self.assertTrue(pdf.content.startswith(b'%PDF'))
        summary = self.client.get('/api/sales/sales/summary/').data
        self.assertEqual((summary['bills'], summary['revenue']), (1, 100))
        self.assertEqual(len(self.client.get('/api/invoicing/invoices/').data), 1)

    def test_cashier_cannot_read_audit_or_invoices(self):
        self.client.force_authenticate(self.users['cashier'])
        self.assertEqual(self.client.get('/api/audit/logs/').data, [])
        self.assertEqual(self.client.get('/api/invoicing/invoices/').data, [])
