"""
Couche Service - Logique métier
Sépare la logique métier des contrôleurs (views)
"""

import uuid
from datetime import timedelta
from django.utils import timezone
from django.db import transaction
from .models import Ticket, TicketTransaction


class TicketService:
    """Service contenant la logique métier pour les tickets"""
    
    @staticmethod
    def generate_ticket_code():
        """
        Génère un code unique pour le ticket
        Format : TKT-XXXXXXXXXXXX (12 caractères hexadécimaux)
        """
        return f"TKT-{uuid.uuid4().hex[:12].upper()}"
    
    @staticmethod
    def calculate_validity_period(ticket_type):
        """
        Calcule la période de validité selon le type de ticket
        
        Args:
            ticket_type (str): Type de ticket (SINGLE, RETURN, DAY_PASS)
        
        Returns:
            datetime: Date d'expiration du ticket
        """
        now = timezone.now()
        
        if ticket_type == 'SINGLE':
            # Trajet simple : valide 2 heures
            return now + timedelta(hours=2)
        elif ticket_type == 'RETURN':
            # Aller-retour : valide 24 heures
            return now + timedelta(days=1)
        elif ticket_type == 'DAY_PASS':
            # Pass journalier : valide jusqu'à minuit
            return now.replace(hour=23, minute=59, second=59)
        else:
            # Par défaut : 2 heures
            return now + timedelta(hours=2)
    
    @staticmethod
    @transaction.atomic  # ✅ Garantit l'atomicité de la transaction
    def purchase_ticket(purchase_data):
        """
        Achète un ticket
        
        La décoration @transaction.atomic garantit que :
        - Soit tout se passe bien (ticket créé + transaction enregistrée)
        - Soit tout est annulé en cas d'erreur (rollback)
        
        Args:
            purchase_data (dict): Données d'achat du ticket
        
        Returns:
            dict: {
                'success': bool,
                'ticket': Ticket | None,
                'message': str
            }
        """
        try:
            # Génération du code unique
            ticket_code = TicketService.generate_ticket_code()
            
            # Calcul de la période de validité
            valid_until = TicketService.calculate_validity_period(
                purchase_data.get('ticket_type', 'SINGLE')
            )
            
            # Création du ticket
            ticket = Ticket.objects.create(
                user_id=purchase_data['user_id'],
                route_id=purchase_data['route_id'],
                ticket_type=purchase_data.get('ticket_type', 'SINGLE'),
                price=purchase_data['price'],
                ticket_code=ticket_code,
                valid_until=valid_until,
                route_name=purchase_data['route_name'],
                departure_station=purchase_data['departure_station'],
                arrival_station=purchase_data['arrival_station'],
                status='ACTIVE'
            )
            
            # ✅ CHANGEMENT : str(ticket.id) au lieu de str(ticket._id)
            # Enregistrement de la transaction
            TicketTransaction.objects.create(
                ticket_id=str(ticket.id),
                user_id=purchase_data['user_id'],
                action='PURCHASE',
                amount=purchase_data['price'],
                payment_method=purchase_data.get('payment_method', 'CARD'),
                payment_reference=purchase_data.get('payment_reference', '')
            )
            
            return {
                'success': True,
                'ticket': ticket,
                'message': 'Ticket acheté avec succès'
            }
            
        except Exception as e:
            return {
                'success': False,
                'ticket': None,
                'message': f'Erreur lors de l\'achat: {str(e)}'
            }
    
    @staticmethod
    def validate_ticket(ticket_code):
        """
        Valide un ticket lors de l'embarquement
        
        Args:
            ticket_code (str): Code unique du ticket
        
        Returns:
            dict: Résultat de la validation
        """
        try:
            ticket = Ticket.objects.get(ticket_code=ticket_code)
            
            # Vérifier si le ticket est valide
            if not ticket.is_valid():
                return {
                    'success': False,
                    'message': 'Ticket invalide ou expiré',
                    'ticket': ticket
                }
            
            # Marquer comme utilisé
            ticket.mark_as_used()
            
            # ✅ CHANGEMENT : str(ticket.id)
            # Enregistrer la transaction
            TicketTransaction.objects.create(
                ticket_id=str(ticket.id),
                user_id=ticket.user_id,
                action='USE',
                amount=0
            )
            
            return {
                'success': True,
                'message': 'Ticket validé avec succès',
                'ticket': ticket
            }
            
        except Ticket.DoesNotExist:
            return {
                'success': False,
                'message': 'Ticket non trouvé',
                'ticket': None
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'Erreur: {str(e)}',
                'ticket': None
            }
    
    @staticmethod
    def cancel_ticket(ticket_id, user_id):
        """
        Annule un ticket
        
        Args:
            ticket_id (str): ID du ticket à annuler
            user_id (str): ID de l'utilisateur (vérification)
        
        Returns:
            dict: Résultat de l'annulation
        """
        try:
            # ✅ CHANGEMENT : id au lieu de _id
            ticket = Ticket.objects.get(id=ticket_id, user_id=user_id)
            
            if ticket.status != 'ACTIVE':
                return {
                    'success': False,
                    'message': 'Le ticket ne peut pas être annulé'
                }
            
            ticket.status = 'CANCELLED'
            ticket.save()
            
            # ✅ CHANGEMENT : str(ticket.id)
            # Enregistrer la transaction d'annulation
            TicketTransaction.objects.create(
                ticket_id=str(ticket.id),
                user_id=user_id,
                action='CANCEL',
                amount=ticket.price
            )
            
            return {
                'success': True,
                'message': 'Ticket annulé avec succès',
                'refund_amount': ticket.price
            }
            
        except Ticket.DoesNotExist:
            return {
                'success': False,
                'message': 'Ticket non trouvé'
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'Erreur: {str(e)}'
            }