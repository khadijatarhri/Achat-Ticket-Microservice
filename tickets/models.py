"""
Modèles de données pour le service de tickets
PostgreSQL + Django ORM
"""

from django.db import models
from django.utils import timezone
import uuid


class Ticket(models.Model):
    """Modèle représentant un ticket de transport"""
    
    # Choix prédéfinis
    STATUS_CHOICES = [
        ('ACTIVE', 'Actif'),
        ('USED', 'Utilisé'),
        ('EXPIRED', 'Expiré'),
        ('CANCELLED', 'Annulé'),
    ]
    
    TYPE_CHOICES = [
        ('SINGLE', 'Trajet Simple'),
        ('RETURN', 'Aller-Retour'),
        ('DAY_PASS', 'Pass Journalier'),
    ]
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        help_text="Identifiant unique du ticket (UUID)"
    )
    
    # Référence à l'utilisateur (ID du service utilisateurs)
    user_id = models.CharField(
        max_length=100,
        db_index=True,
        help_text="ID de l'utilisateur propriétaire du ticket"
    )
    
    # Référence au trajet (ID du service trajets)
    route_id = models.CharField(
        max_length=100,
        db_index=True,
        help_text="ID du trajet associé au ticket"
    )
    
    # Informations du ticket
    ticket_type = models.CharField(
        max_length=20,
        choices=TYPE_CHOICES,
        default='SINGLE',
        help_text="Type de ticket acheté"
    )
    
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Prix du ticket en dirhams"
    )
    
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='ACTIVE',
        db_index=True,
        help_text="Statut actuel du ticket"
    )
    
    ticket_code = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,
        help_text="Code unique du ticket"
    )
    
    # Dates et heures
    purchase_date = models.DateTimeField(
        auto_now_add=True,
        help_text="Date et heure d'achat du ticket"
    )
    
    valid_until = models.DateTimeField(
        help_text="Date et heure d'expiration du ticket"
    )
    
    used_date = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Date et heure d'utilisation du ticket"
    )
    
    # Informations du trajet (dénormalisées)
    route_name = models.CharField(
        max_length=200,
        help_text="Nom du trajet"
    )
    
    departure_station = models.CharField(
        max_length=200,
        help_text="Station de départ"
    )
    
    arrival_station = models.CharField(
        max_length=200,
        help_text="Station d'arrivée"
    )
    
    # Métadonnées
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Date de création de l'enregistrement"
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="Date de dernière modification"
    )
    
    class Meta:
        db_table = 'tickets'
        ordering = ['-purchase_date']
        verbose_name = 'Ticket'
        verbose_name_plural = 'Tickets'
        
        # Index pour améliorer les performances
        indexes = [
            models.Index(fields=['user_id', 'status']),
            models.Index(fields=['status', 'valid_until']),
        ]
    
    def __str__(self):
        return f"Ticket {self.ticket_code} - {self.user_id}"
    
    def is_valid(self):
        """Vérifie si le ticket est encore valide"""
        return (
            self.status == 'ACTIVE' and 
            self.valid_until > timezone.now()
        )
    
    def mark_as_used(self):
        """Marque le ticket comme utilisé"""
        self.status = 'USED'
        self.used_date = timezone.now()
        self.save()
    
    def cancel(self):
        """Annule le ticket"""
        if self.status == 'ACTIVE':
            self.status = 'CANCELLED'
            self.save()
            return True
        return False


class TicketTransaction(models.Model):
    """Historique des transactions de tickets"""
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    ticket_id = models.CharField(
        max_length=100,
        db_index=True,
        help_text="ID du ticket concerné"
    )
    
    user_id = models.CharField(
        max_length=100,
        db_index=True,
        help_text="ID de l'utilisateur"
    )
    
    action = models.CharField(
        max_length=50,
        help_text="Action effectuée (PURCHASE, USE, CANCEL, REFUND)"
    )
    
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Montant de la transaction"
    )
    
    payment_method = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        help_text="Méthode de paiement"
    )
    
    payment_reference = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        help_text="Référence de paiement externe"
    )
    
    timestamp = models.DateTimeField(
        auto_now_add=True,
        help_text="Date et heure de la transaction"
    )
    
    class Meta:
        db_table = 'ticket_transactions'
        ordering = ['-timestamp']
        verbose_name = 'Transaction de Ticket'
        verbose_name_plural = 'Transactions de Tickets'
        
        indexes = [
            models.Index(fields=['ticket_id', 'timestamp']),
            models.Index(fields=['user_id', 'timestamp']),
        ]
    
    def __str__(self):
        return f"Transaction {self.action} - {self.ticket_id}"