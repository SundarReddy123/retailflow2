from shops.scoping import ScopedViewSet
from .models import Notification
from .serializers import NotificationSerializer


class MarkReadSerializer(NotificationSerializer):
    class Meta(NotificationSerializer.Meta):
        read_only_fields = ['branch', 'product', 'message']


class NotificationViewSet(ScopedViewSet):
    """Branch staff can read alerts and mark them read. Signals create them."""
    queryset = Notification.objects.all()
    serializer_class = MarkReadSerializer
    http_method_names = ['get', 'patch', 'head', 'options']

    def target(self, value):
        return value('branch').id, []
