from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view
from rest_framework.response import Response
from django.shortcuts import render
from .models import Ticket, TicketTransaction
from .serializers import (
    TicketSerializer, 
    TicketPurchaseSerializer,
    TicketValidationSerializer,
    TicketTransactionSerializer
)
from .services import TicketService

class TicketViewSet(viewsets.ModelViewSet):
    """ViewSet pour gérer les tickets"""
    queryset = Ticket.objects.all()
    serializer_class = TicketSerializer
    
    def get_queryset(self):
        queryset = Ticket.objects.all()
        user_id = self.request.query_params.get('user_id', None)
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        return queryset
    
    @action(detail=False, methods=['post'])
    def purchase(self, request):
        """POST /api/tickets/purchase/"""
        serializer = TicketPurchaseSerializer(data=request.data)
        
        if serializer.is_valid():
            result = TicketService.purchase_ticket(serializer.validated_data)
            
            if result['success']:
                ticket_serializer = TicketSerializer(result['ticket'])
                return Response({
                    'success': True,
                    'message': result['message'],
                    'ticket': ticket_serializer.data
                }, status=status.HTTP_201_CREATED)
            else:
                return Response({
                    'success': False,
                    'message': result['message']
                }, status=status.HTTP_400_BAD_REQUEST)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['post'])
    def validate(self, request):
        """POST /api/tickets/validate/"""
        serializer = TicketValidationSerializer(data=request.data)
        
        if serializer.is_valid():
            ticket_code = serializer.validated_data['ticket_code']
            result = TicketService.validate_ticket(ticket_code)
            
            if result['success']:
                ticket_serializer = TicketSerializer(result['ticket'])
                return Response({
                    'success': True,
                    'message': result['message'],
                    'ticket': ticket_serializer.data
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    'success': False,
                    'message': result['message']
                }, status=status.HTTP_400_BAD_REQUEST)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """POST /api/tickets/{id}/cancel/"""
        user_id = request.data.get('user_id')
        
        if not user_id:
            return Response({
                'success': False,
                'message': 'user_id requis'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        result = TicketService.cancel_ticket(pk, user_id)
        
        if result['success']:
            return Response(result, status=status.HTTP_200_OK)
        else:
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def my_tickets(self, request):
        """GET /api/tickets/my_tickets/?user_id=XXX"""
        user_id = request.query_params.get('user_id')
        
        if not user_id:
            return Response({
                'success': False,
                'message': 'user_id requis'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        tickets = Ticket.objects.filter(user_id=user_id).order_by('-purchase_date')
        serializer = TicketSerializer(tickets, many=True)
        
        return Response({
            'success': True,
            'count': tickets.count(),
            'tickets': serializer.data
        })
    
    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """GET /api/tickets/statistics/"""
        return Response({
            'total_tickets': Ticket.objects.count(),
            'active_tickets': Ticket.objects.filter(status='ACTIVE').count(),
            'used_tickets': Ticket.objects.filter(status='USED').count(),
            'cancelled_tickets': Ticket.objects.filter(status='CANCELLED').count(),
            'expired_tickets': Ticket.objects.filter(status='EXPIRED').count()
        })


class TicketTransactionViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet pour consulter l'historique des transactions"""
    queryset = TicketTransaction.objects.all()
    serializer_class = TicketTransactionSerializer
    
    def get_queryset(self):
        queryset = TicketTransaction.objects.all()
        user_id = self.request.query_params.get('user_id')
        ticket_id = self.request.query_params.get('ticket_id')
        
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        if ticket_id:
            queryset = queryset.filter(ticket_id=ticket_id)
        
        return queryset


# Vues HTML pour tests
@api_view(['GET'])
def index_view(request):
    return render(request, 'index.html')

@api_view(['GET'])
def buy_ticket_view(request):
    return render(request, 'buy_ticket.html')

@api_view(['GET'])
def my_tickets_view(request):
    return render(request, 'my_tickets.html')