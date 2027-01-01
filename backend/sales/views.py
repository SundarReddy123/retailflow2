from django.db.models import Q
from rest_framework import viewsets, permissions
from .models import Sale, SaleItem
from io import BytesIO
from django.db.models import Count, Sum
from django.http import HttpResponse
from reportlab.pdfgen import canvas
from rest_framework.decorators import action
from rest_framework.response import Response
from invoicing.models import Invoice
from shops.access import roles_by_branch
from .serializers import SaleSerializer, SaleItemSerializer


class SaleViewSet(viewsets.ModelViewSet):
    queryset = Sale.objects.all()
    serializer_class = SaleSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ['get', 'post', 'head', 'options']

    @action(detail=False)
    def summary(self, request):
        sales = self.get_queryset().order_by()
        if request.query_params.get('branch', '').isdigit():
            sales = sales.filter(branch_id=request.query_params['branch'])
        top = (SaleItem.objects.filter(sale__in=sales).values('product__name')
               .annotate(sold=Sum('quantity')).order_by('-sold')[:5])
        return Response({
            **sales.aggregate(bills=Count('id'), revenue=Sum('total_amount')),
            'payments': list(sales.values('payment_method').annotate(total=Sum('total_amount'))),
            'top_products': list(top),
        })

    @action(detail=True)
    def invoice(self, request, pk=None):
        sale = self.get_object()
        inv, _ = Invoice.objects.get_or_create(sale=sale, defaults={'invoice_number': f'INV-{sale.id:06d}'})
        buf = BytesIO()
        pdf = canvas.Canvas(buf)
        pdf.drawString(50, 800, f'{sale.branch.name} - {inv.invoice_number}')
        pdf.drawString(50, 780, sale.created_at.strftime('%d %b %Y'))
        y = 750
        for item in SaleItem.objects.filter(sale=sale).select_related('product'):
            if y < 60:
                pdf.showPage()
                y = 800
            pdf.drawString(50, y, f'{item.product.name} x {item.quantity}')
            pdf.drawRightString(500, y, f'Rs. {item.subtotal}')
            y -= 18
        pdf.drawRightString(500, y - 12, f'Total: Rs. {sale.total_amount}')
        pdf.save()
        return HttpResponse(buf.getvalue(), content_type='application/pdf',
                            headers={'Content-Disposition': f'attachment; filename="{inv.invoice_number}.pdf"'})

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