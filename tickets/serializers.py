"""
Serializers pour l'API REST
Conversion Python ↔ JSON
"""

from rest_framework import serializers
from .models import Ticket, TicketTransaction


class TicketSerializer(serializers.ModelSerializer):
    """Serializer principal pour le modèle Ticket"""
    
    # ✅ CHANGEMENT : source='id' au lieu de source='_id'
    ticket_id = serializers.UUIDField(source='id', read_only=True)
    is_valid = serializers.SerializerMethodField()
    
    class Meta:
        model = Ticket
        fields = [
            'ticket_id', 'user_id', 'route_id', 'ticket_type',
            'price', 'status', 'ticket_code', 'purchase_date',
            'valid_until', 'used_date', 'route_name',
            'departure_station', 'arrival_station', 'is_valid',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'ticket_id', 'ticket_code', 'purchase_date',
            'used_date', 'created_at', 'updated_at'
        ]
    
    def get_is_valid(self, obj):
        """Calcule si le ticket est valide"""
        return obj.is_valid()


class TicketPurchaseSerializer(serializers.Serializer):
    """Serializer pour l'achat d'un ticket"""
    
    user_id = serializers.CharField(required=True, max_length=100)
    route_id = serializers.CharField(required=True, max_length=100)
    ticket_type = serializers.ChoiceField(
        choices=['SINGLE', 'RETURN', 'DAY_PASS'],
        default='SINGLE'
    )
    route_name = serializers.CharField(required=True, max_length=200)
    departure_station = serializers.CharField(required=True, max_length=200)
    arrival_station = serializers.CharField(required=True, max_length=200)
    price = serializers.DecimalField(max_digits=10, decimal_places=2, required=True)
    payment_method = serializers.CharField(required=False, default='CARD')
    payment_reference = serializers.CharField(required=False, allow_blank=True)
    
    def validate_price(self, value):
        """Validation du prix"""
        if value <= 0:
            raise serializers.ValidationError("Le prix doit être supérieur à 0")
        if value > 1000:
            raise serializers.ValidationError("Le prix ne peut pas dépasser 1000 DH")
        return value
    
    def validate(self, data):
        """Validation globale"""
        if data['departure_station'] == data['arrival_station']:
            raise serializers.ValidationError(
                "La station de départ doit être différente de la station d'arrivée"
            )
        return data


class TicketValidationSerializer(serializers.Serializer):
    """Serializer pour la validation d'un ticket"""
    
    ticket_code = serializers.CharField(required=True, max_length=50)
    
    def validate_ticket_code(self, value):
        """Validation du format du code"""
        value = value.upper().strip()
        if not value.startswith('TKT-'):
            raise serializers.ValidationError(
                "Le code ticket doit commencer par 'TKT-'"
            )
        return value


class TicketTransactionSerializer(serializers.ModelSerializer):
    """Serializer pour l'historique des transactions"""
    
    transaction_id = serializers.UUIDField(source='id', read_only=True)
    
    class Meta:
        model = TicketTransaction
        fields = [
            'transaction_id', 'ticket_id', 'user_id', 'action',
            'amount', 'payment_method', 'payment_reference', 'timestamp'
        ]
        read_only_fields = ['transaction_id', 'timestamp']