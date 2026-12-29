from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from shops.access import roles_by_branch
from shops.models import Branch


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        roles = roles_by_branch(user)
        return Response({
            'branches': [{'id': b.id, 'name': b.name, 'chain': b.chain_id, 'roles': sorted(roles[b.id])}
                         for b in Branch.objects.filter(id__in=roles).order_by('name')],
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'phone_number': user.phone_number,
        })