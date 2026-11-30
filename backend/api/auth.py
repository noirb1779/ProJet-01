from rest_framework import permissions
from .models import Etudiant, Entreprise, Offre

def get_user_from_token(request):
    """
    Extracts the token from the Authorization header and returns the user (Etudiant or Entreprise) and their type.
    Returns (None, None) if the token is invalid or not found.
    """
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return None, None
    
    token = auth_header.split(' ')[1]
    
    etudiant = Etudiant.objects.filter(token=token).first()
    if etudiant:
        return etudiant, 'etudiant'
        
    entreprise = Entreprise.objects.filter(token=token).first()
    if entreprise:
        return entreprise, 'entreprise'
        
    return None, None

class IsAuthenticated(permissions.BasePermission):
    """
    Allows access only to authenticated users.
    """
    def has_permission(self, request, view):
        user, user_type = get_user_from_token(request)
        request.user, request.user_type = user, user_type 
        return user is not None

class IsConversationParticipant(permissions.BasePermission):
    """
    Allows access only to participants of a conversation.
    Assumes the view has a 'conversation' object.
    """
    def has_permission(self, request, view):
        
        return True

    def has_object_permission(self, request, view, obj):
        user = getattr(request, 'user', None)
        user_type = getattr(request, 'user_type', None)

        if not user:
            return False
        
        
        if user_type == 'etudiant':
            return obj.etudiant == user
        elif user_type == 'entreprise':
            return obj.entreprise == user
        return False

class IsAuthenticatedOrReadOnly(permissions.BasePermission):
    """Lecture publique d'un fil ; écriture réservée aux porteurs d'un token."""

    def has_permission(self, request, view):
        user, user_type = get_user_from_token(request)
        request.user, request.user_type = user, user_type
        if request.method in permissions.SAFE_METHODS:
            return True
        return user is not None


class IsCommentAuthor(permissions.BasePermission):
    """Lecture publique aux authentifiés ; modification réservée à l'auteur."""

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True

        user = getattr(request, 'user', None)
        user_type = getattr(request, 'user_type', None)
        if not user:
            return False
        if user_type == 'etudiant':
            return obj.auteur_etudiant_id == user.pk
        if user_type == 'entreprise':
            return obj.auteur_entreprise_id == user.pk
        return False


class IsPostAuthor(IsCommentAuthor):
    """Lecture publique d'un post ; modification réservée à son auteur."""


class IsOffreOwner(permissions.BasePermission):
    """
    Custom permission to only allow the owner of an offer to view its candidates.
    """
    def has_permission(self, request, view):
        # The view must have an 'offre' object, which we'll get from the URL.
        try:
            offre_id = view.kwargs['offre_id']
            offre = Offre.objects.get(pk=offre_id)
        except (KeyError, Offre.DoesNotExist):
            return False # Deny permission if offer_id is not in URL or offer doesn't exist

        # Check if the user is an 'entreprise' and is the owner of the offer
        user = getattr(request, 'user', None)
        user_type = getattr(request, 'user_type', None)
        
        return user_type == 'entreprise' and offre.entreprise == user

class IsCandidatureOwner(permissions.BasePermission):
    """
    Custom permission to only allow the owner of the related offer to modify a candidature.
    """
    def has_object_permission(self, request, view, obj):
        # obj here is a Candidature instance.
        user = getattr(request, 'user', None)
        user_type = getattr(request, 'user_type', None)

        if not user or user_type != 'entreprise':
            return False
        
        # Check if the request.user is the owner of the offer linked to the candidature.
        return obj.offre.entreprise == user
