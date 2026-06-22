from rest_framework import generics, permissions, status
from rest_framework.response import Response
from .models import Payment
from .serializers import PaymentSerializer
from drf_yasg.utils import swagger_auto_schema

class PaymentVerifyView(generics.GenericAPIView):
    serializer_class = PaymentSerializer
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(tags=['Payments'])
    def post(self, request, *args, **kwargs):
        # In a real app, you'd verify the transaction with a provider like Stripe or PayPal here
        transaction_id = request.data.get('transaction_id')
        payment_id = request.data.get('payment_id')
        
        try:
            payment = Payment.objects.get(id=payment_id)
            payment.transaction_id = transaction_id
            payment.status = 'completed'
            payment.save()
            return Response({'message': 'Payment verified successfully.'}, status=status.HTTP_200_OK)
        except Payment.DoesNotExist:
            return Response({'detail': 'Payment not found.'}, status=status.HTTP_404_NOT_FOUND)
