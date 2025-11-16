"""
Configuration des URLs du projet
"""

from django.contrib import admin
from django.urls import path, include
from tickets.views import index_view, buy_ticket_view, my_tickets_view

from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView
)

urlpatterns = [
    # Interface d'administration Django
    path('admin/', admin.site.urls),
    
    # ✅ NOUVEAU : Documentation API automatique (Swagger)
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
    
    # API REST
    path('api/', include('tickets.urls')),
    
    # Pages HTML pour tests
    path('', index_view, name='index'),
    path('buy/', buy_ticket_view, name='buy_ticket'),
    path('my-tickets/', my_tickets_view, name='my_tickets'),
]