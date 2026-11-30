from rest_framework import serializers
from .models import (
    AlerteOffre, Candidature, Comment, Conversation, DemandeCoach, Entreprise,
    Etudiant, Message, Offre, Post,
)
from .render import render_entry
from .validators import validate_community_content

class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ['id', 'conversation', 'sender_etudiant', 'sender_entreprise', 'content', 'timestamp']
        read_only_fields = ['id', 'timestamp']

# --- Serializers for nested, read-only representations ---
class EtudiantInfoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Etudiant
        fields = ['id', 'nom', 'prenom']

class EntrepriseInfoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Entreprise
        fields = ['id', 'company']

class OffreInfoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Offre
        fields = ['id', 'titre']

# --- Main Conversation Serializers ---

# Serializer for LISTING conversations
class ConversationListSerializer(serializers.ModelSerializer):
    etudiant = EtudiantInfoSerializer(read_only=True)
    entreprise = EntrepriseInfoSerializer(read_only=True)
    offre = OffreInfoSerializer(read_only=True)
    
    class Meta:
        model = Conversation
        fields = ['id', 'offre', 'etudiant', 'entreprise', 'created_at']

# Serializer for RETRIEVING a single conversation with messages
class ConversationDetailSerializer(serializers.ModelSerializer):
    etudiant = EtudiantInfoSerializer(read_only=True)
    entreprise = EntrepriseInfoSerializer(read_only=True)
    offre = OffreInfoSerializer(read_only=True)
    messages = MessageSerializer(many=True, read_only=True)

    class Meta:
        model = Conversation
        fields = ['id', 'offre', 'etudiant', 'entreprise', 'created_at', 'messages']

# Serializer for CREATING a conversation
class ConversationCreateSerializer(serializers.ModelSerializer):
    etudiant = serializers.PrimaryKeyRelatedField(queryset=Etudiant.objects.all(), required=False)
    entreprise = serializers.PrimaryKeyRelatedField(queryset=Entreprise.objects.all(), required=True)
    offre = serializers.PrimaryKeyRelatedField(queryset=Offre.objects.all(), required=False, allow_null=True)

    class Meta:
        model = Conversation
        fields = ['offre', 'etudiant', 'entreprise']

    def validate(self, data):
        """
        Check that a conversation between this student and company for this specific offer doesn't already exist.
        If no offer is provided, check for a generic conversation between the student and company.
        """
        etudiant = self.context['request'].user
        entreprise = data.get('entreprise')
        offre = data.get('offre')

        query = Conversation.objects.filter(etudiant=etudiant, entreprise=entreprise)
        
        if offre:
            query = query.filter(offre=offre)
            if query.exists():
                raise serializers.ValidationError("Vous avez déjà une conversation avec cette entreprise pour cette offre.")
        else:
            # If no offer is specified, check for a conversation without an offer
            query = query.filter(offre__isnull=True)
            if query.exists():
                raise serializers.ValidationError("Vous avez déjà une conversation générale avec cette entreprise.")

        return data

class CandidatureSerializer(serializers.ModelSerializer):
    class Meta:
        model = Candidature
        fields = ['id', 'offre', 'etudiant', 'competences', 'lettre_motivation', 'cv', 'date_candidature', 'status']
        read_only_fields = ['id', 'etudiant', 'date_candidature']

# --- Serializers for Dashboard ---

class OffreForCandidatureSerializer(serializers.ModelSerializer):
    entreprise = EntrepriseInfoSerializer(read_only=True)
    class Meta:
        model = Offre
        fields = ['id', 'titre', 'entreprise']

class CandidatureEtudiantSerializer(serializers.ModelSerializer):
    offre = OffreForCandidatureSerializer(read_only=True)
    class Meta:
        model = Candidature
        fields = ['id', 'offre', 'date_candidature', 'status']

class OffreEntrepriseSerializer(serializers.ModelSerializer):
    candidate_count = serializers.SerializerMethodField()

    class Meta:
        model = Offre
        fields = ['id', 'titre', 'date_creation', 'type_offre', 'candidate_count']

    def get_candidate_count(self, obj):
        return obj.candidatures.count()

class EtudiantDetailsSerializer(serializers.ModelSerializer):
    class Meta:
        model = Etudiant
        fields = ['id', 'nom', 'prenom', 'email', 'niveau_etude']

class CandidatureDetailsSerializer(serializers.ModelSerializer):
    etudiant = EtudiantDetailsSerializer(read_only=True)
    cv_url = serializers.SerializerMethodField()

    class Meta:
        model = Candidature
        fields = [
            'id', 'etudiant', 'competences', 'lettre_motivation', 
            'cv_url', 'date_candidature', 'status'
        ]

    def get_cv_url(self, obj):
        if obj.cv:
            return self.context['request'].build_absolute_uri(obj.cv.url)
        return None

class CandidatureStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Candidature
        fields = ['status']


# --------------------------------------------------------------------------- #
# Alertes d'offres
# --------------------------------------------------------------------------- #

class AlerteOffreSerializer(serializers.ModelSerializer):
    """Abonnement aux alertes ; l'étudiant est injecté par la vue."""

    class Meta:
        model = AlerteOffre
        fields = [
            'id', 'nom', 'email', 'mots_cles', 'type_offre', 'secteur', 'lieu',
            'est_active', 'derniere_notification', 'date_creation',
        ]
        read_only_fields = ['id', 'derniere_notification', 'date_creation']


# --------------------------------------------------------------------------- #
# Accompagnement par un coach
# --------------------------------------------------------------------------- #

class DemandeCoachSerializer(serializers.ModelSerializer):
    """Demande publique ; l'étudiant connecté et le statut sont injectés par la vue."""

    class Meta:
        model = DemandeCoach
        fields = [
            'id', 'prenom', 'nom', 'email', 'telephone', 'besoin', 'message',
            'statut', 'date_creation',
        ]
        read_only_fields = ['id', 'statut', 'date_creation']
        extra_kwargs = {
            'prenom': {'required': True, 'allow_blank': False},
            'nom': {'required': True, 'allow_blank': False},
            'telephone': {'required': False, 'allow_blank': True},
        }

    def validate_message(self, value):
        if len(value.strip()) < 10:
            raise serializers.ValidationError(
                'Décrivez votre demande en au moins 10 caractères.'
            )
        return value.strip()


# --------------------------------------------------------------------------- #
# Communauté : posts et fil de discussion hiérarchique
# --------------------------------------------------------------------------- #

def author_display_name(obj):
    """Nom lisible d'un auteur étudiant ou entreprise."""
    author = obj.auteur
    if author is None:
        return None
    if isinstance(author, Etudiant):
        return f"{author.prenom} {author.nom}".strip()
    return author.company


class PostSerializer(serializers.ModelSerializer):
    """Lecture d'un post de la communauté, avec le nombre de commentaires."""

    auteur = serializers.SerializerMethodField()
    auteur_type = serializers.SerializerMethodField()
    comment_count = serializers.SerializerMethodField()
    rendu = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = [
            'id', 'titre', 'contenu', 'auteur', 'auteur_type',
            'date_creation', 'date_modification', 'comment_count', 'rendu',
        ]
        read_only_fields = fields

    def get_auteur(self, obj):
        return author_display_name(obj)

    def get_auteur_type(self, obj):
        if obj.auteur_etudiant_id:
            return 'etudiant'
        if obj.auteur_entreprise_id:
            return 'entreprise'
        return None

    def get_comment_count(self, obj):
        annotated = getattr(obj, 'comment_count', None)
        return annotated if annotated is not None else obj.commentaires.count()

    def get_rendu(self, obj):
        """Version structurée et filtrée du contenu du post."""
        return render_entry(
            auteur=author_display_name(obj),
            horodatage=obj.date_creation,
            contenu=obj.contenu,
        )


class PostWriteSerializer(serializers.ModelSerializer):
    """Création et édition d'un post ; l'auteur est injecté par la vue."""

    class Meta:
        model = Post
        fields = ['titre', 'contenu']

    def validate_titre(self, value):
        return validate_community_content(value, 'titre du post')

    def validate_contenu(self, value):
        return validate_community_content(value, 'contenu du post')


def build_children_map(comments):
    """
    Indexe une liste plate de commentaires par ``parent_id``.

    Le sérialiseur récursif se sert de cette carte pour produire un arbre complet
    en un seul passage, quelle que soit la profondeur, sans requête N+1.
    """
    children = {}
    for comment in comments:
        children.setdefault(comment.parent_id, []).append(comment)
    for siblings in children.values():
        siblings.sort(key=lambda item: (item.date_creation, item.pk))
    return children


class CommentTreeSerializer(serializers.ModelSerializer):
    """Représentation en arbre : chaque commentaire contient ses ``replies``."""

    auteur = serializers.SerializerMethodField()
    auteur_type = serializers.SerializerMethodField()
    profondeur = serializers.ReadOnlyField()
    reply_count = serializers.SerializerMethodField()
    replies = serializers.SerializerMethodField()
    rendu = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = [
            'id', 'post', 'parent', 'auteur', 'auteur_type',
            'auteur_etudiant', 'auteur_entreprise', 'contenu',
            'date_creation', 'date_modification', 'profondeur',
            'reply_count', 'replies', 'rendu',
        ]
        read_only_fields = fields

    def get_auteur(self, obj):
        return author_display_name(obj)

    def get_auteur_type(self, obj):
        if obj.auteur_etudiant_id:
            return 'etudiant'
        if obj.auteur_entreprise_id:
            return 'entreprise'
        return None

    def _children_map(self):
        if 'children_map' not in self.context:
            queryset = Comment.objects.select_related(
                'auteur_etudiant', 'auteur_entreprise'
            ).order_by('date_creation', 'id')

            target = self.instance
            if isinstance(target, list):
                if target:
                    queryset = queryset.filter(post_id=target[0].post_id)
            elif target is not None:
                queryset = queryset.filter(post_id=target.post_id)

            self.context['children_map'] = build_children_map(queryset)
        return self.context['children_map']

    def get_reply_count(self, obj):
        return len(self._children_map().get(obj.pk, []))

    def get_replies(self, obj):
        children = self._children_map().get(obj.pk, [])
        if not children:
            return []
        # Même contexte : la carte des enfants est partagée à tous les niveaux.
        return CommentTreeSerializer(children, many=True, context=self.context).data

    def get_rendu(self, obj):
        """Version structurée et filtrée du contenu du commentaire."""
        return render_entry(
            auteur=author_display_name(obj),
            horodatage=obj.date_creation,
            contenu=obj.contenu,
        )


class CommentWriteSerializer(serializers.ModelSerializer):
    """Création, édition et ré-attachement d'un commentaire dans l'arbre."""

    post = serializers.PrimaryKeyRelatedField(
        queryset=Post.objects.all(), required=False
    )
    parent = serializers.PrimaryKeyRelatedField(
        queryset=Comment.objects.all(), required=False, allow_null=True
    )

    class Meta:
        model = Comment
        fields = ['post', 'parent', 'contenu']

    def validate_contenu(self, value):
        return validate_community_content(value, 'contenu du commentaire')

    def validate(self, data):
        parent = data.get('parent')
        post = data.get('post')

        # Lier une réponse suffit à déterminer son post.
        if parent and not post:
            data['post'] = parent.post
        elif not post and self.instance:
            data['post'] = self.instance.post

        if not data.get('post') and not (self.instance and self.instance.post_id):
            raise serializers.ValidationError('Un post est requis.')

        if parent:
            target_post = data['post']
            if parent.post_id != target_post.pk:
                raise serializers.ValidationError(
                    'Le commentaire parent appartient à un autre post.'
                )
            if self.instance and self.instance.pk == parent.pk:
                raise serializers.ValidationError(
                    'Un commentaire ne peut pas être sa propre réponse.'
                )
            if self.instance and self.instance.is_descendant(parent):
                raise serializers.ValidationError(
                    'Impossible de déplacer un commentaire sous l’un de ses descendants.'
                )

        request = self.context.get('request')
        if not request or not getattr(request, 'user', None) or getattr(request, 'user_type', None) not in ('etudiant', 'entreprise'):
            raise serializers.ValidationError('Un auteur authentifié est requis.')
        return data
