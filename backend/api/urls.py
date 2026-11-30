from django.urls import path
from . import views

urlpatterns = [
    path('health', views.health, name='health'),
    path('stats/', views.stats, name='stats'),
    path('register/entreprise/', views.register_entreprise, name='register_entreprise'),
    path('register/etudiant/', views.register_etudiant, name='register_etudiant'),
    path('etudiant/profile/', views.etudiant_profile, name='etudiant_profile'),
    path('etudiant/candidatures/', views.get_etudiant_candidatures, name='get_etudiant_candidatures'),
    path('login/', views.login, name='login'),
    path('entreprises/', views.get_approved_entreprises, name='get_approved_entreprises'),
    path('entreprises/<int:entreprise_id>/', views.get_entreprise_detail, name='get_entreprise_detail'),
    path('entreprises/<int:entreprise_id>/offres/', views.get_offers_by_entreprise, name='get_offers_by_entreprise'),
    path('offres/public/', views.get_public_offres, name='get_public_offres'),
    path('offres/import/', views.import_offres, name='import_offres'),
    path('offres/', views.offre_list_create, name='offre_list_create'),
    path('offres/<int:offre_id>/', views.offre_detail, name='offre_detail'),
    path('offres/<int:offre_id>/candidatures/', views.CandidatureListView.as_view(), name='candidature-list'),
    path('entreprise/profile/', views.entreprise_profile, name='entreprise_profile'),
    path('entreprise/offres/', views.get_entreprise_offres, name='get_entreprise_offres'),
    path('offres/public/<int:offre_id>/', views.get_offre_detail, name='get_offre_detail'),
    
    # Messaging URLs
    path('conversations/', views.ConversationListCreateAPIView.as_view(), name='conversation-list-create'),
    path('conversations/<int:pk>/', views.ConversationDetailView.as_view(), name='conversation-detail'),
    path('conversations/<int:conversation_id>/messages/', views.MessageListCreateAPIView.as_view(), name='message-list-create'),
    
    # Communauté : posts indépendants des offres + fil de discussion hiérarchique
    path('posts/', views.PostListCreateAPIView.as_view(), name='post-list-create'),
    path('posts/<int:pk>/', views.PostDetailAPIView.as_view(), name='post-detail'),
    path('posts/<int:post_id>/commentaires/', views.CommentListCreateAPIView.as_view(), name='comment-list-create'),
    path('commentaires/<int:parent_id>/replies/', views.CommentReplyCreateAPIView.as_view(), name='comment-reply-create'),
    path('commentaires/<int:pk>/', views.CommentDetailAPIView.as_view(), name='comment-detail'),

    # Candidature URLs
    path('candidatures/', views.CandidatureCreateAPIView.as_view(), name='candidature-create'),
    path('candidatures/<int:pk>/update-status/', views.CandidatureStatusUpdateView.as_view(), name='candidature-update-status'),

    # Alertes d'offres personnalisées (étudiants connectés)
    path('alertes/', views.liste_alertes, name='alerte-list'),
    path('alertes/<int:alerte_id>/', views.detail_alerte, name='alerte-detail'),

    # Accompagnement : toute personne peut solliciter un coach
    path('coach/', views.demander_coach, name='demande-coach'),
]
