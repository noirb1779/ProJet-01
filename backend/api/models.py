from django.db import models
from django.core.exceptions import ValidationError

class Entreprise(models.Model):
    first_name = models.CharField(max_length=255)
    last_name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    job_title = models.CharField(max_length=255)
    company = models.CharField(max_length=255)
    company_size = models.CharField(max_length=50)
    industry = models.CharField(max_length=100)
    how_did_you_hear = models.CharField(max_length=100, blank=True, null=True)
    mot_de_passe = models.CharField(max_length=255, default='temp_password')
    is_approved = models.BooleanField(default=False)
    token = models.CharField(max_length=255, blank=True, null=True, unique=True)
    logo_url = models.URLField(max_length=255, blank=True, null=True)
    website_link = models.URLField(max_length=255, blank=True, null=True)
    creation_year = models.PositiveIntegerField(blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    photo_profil = models.FileField(upload_to='profils/entreprises/', blank=True, null=True)
    is_scraped = models.BooleanField(default=False)

    def __str__(self):
        return self.company

class Etudiant(models.Model):
    nom = models.CharField(max_length=255)
    prenom = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    mot_de_passe = models.CharField(max_length=255)
    token = models.CharField(max_length=255, blank=True, null=True, unique=True)
    phone_number = models.CharField(max_length=30, blank=True, null=True)
    date_naissance = models.DateField(blank=True, null=True)
    niveau_etude = models.CharField(max_length=255, blank=True, null=True)
    photo_profil = models.FileField(upload_to='profils/etudiants/', blank=True, null=True)

    def __str__(self):
        return f"{self.prenom} {self.nom}"

class Offre(models.Model):
    TYPE_CHOICES = [
        ('Stage', 'Stage'),
        ('Emploi', 'Emploi'),
        ('Alternance', 'Alternance'),
        ('Formation', 'Formation'),
    ]

    entreprise = models.ForeignKey(Entreprise, on_delete=models.CASCADE, related_name='offres')
    type_offre = models.CharField(max_length=50, choices=TYPE_CHOICES)
    titre = models.CharField(max_length=255)
    description = models.TextField()
    date_creation = models.DateTimeField(auto_now_add=True)

    # Enrichissement des offres (importées ou créées depuis le site)
    location = models.CharField(max_length=255, blank=True, null=True)
    country = models.CharField(max_length=100, blank=True, null=True)
    sector = models.CharField(max_length=100, blank=True, null=True)
    duration = models.CharField(max_length=100, blank=True, null=True)
    salary = models.CharField(max_length=100, blank=True, null=True)
    date_publication = models.DateField(blank=True, null=True)
    source_name = models.CharField(max_length=255, blank=True, null=True)
    source_url = models.URLField(max_length=500, blank=True, null=True)
    source_key = models.CharField(max_length=64, blank=True, null=True, unique=True)
    is_scraped = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.titre} - {self.entreprise.company}"


class AlerteOffre(models.Model):
    """Abonnement d'un étudiant aux nouvelles offres correspondant à ses préférences."""

    etudiant = models.ForeignKey(
        Etudiant, on_delete=models.CASCADE, related_name='alertes'
    )
    nom = models.CharField(max_length=100, default='Mon alerte')
    email = models.EmailField(
        help_text="Adresse qui reçoit le récapitulatif (différente de l'email de compte possible)."
    )
    mots_cles = models.CharField(
        max_length=255,
        blank=True,
        help_text="Mots-clés séparés par des virgules (tous doivent être présents).",
    )
    type_offre = models.CharField(max_length=50, choices=Offre.TYPE_CHOICES, blank=True)
    secteur = models.CharField(max_length=100, blank=True)
    lieu = models.CharField(
        max_length=100,
        blank=True,
        help_text="Ville ou « Remote », plusieurs valeurs séparées par des virgules.",
    )
    est_active = models.BooleanField(default=True)
    derniere_notification = models.DateTimeField(blank=True, null=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date_creation']
        indexes = [
            models.Index(fields=['est_active', 'derniere_notification']),
        ]

    def __str__(self):
        return f"{self.nom} — {self.email}"

    def correspond(self, offre):
        """Délègue la comparaison au service dédié pour garder le modèle léger."""
        from .services.alert_matching import offre_correspond_a_alerte

        return offre_correspond_a_alerte(self, offre)


class AlerteEnvoi(models.Model):
    """Trace d'une offre déjà notifiée à une alerte (évite les emails en doublon)."""

    alerte = models.ForeignKey(AlerteOffre, on_delete=models.CASCADE, related_name='envois')
    offre = models.ForeignKey(Offre, on_delete=models.CASCADE, related_name='alertes_envoyees')
    date_envoi = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_envoi']
        constraints = [
            models.UniqueConstraint(
                fields=['alerte', 'offre'], name='unique_alerte_offre_envoi'
            ),
        ]

    def __str__(self):
        return f"{self.alerte.nom} -> {self.offre.titre}"


class Conversation(models.Model):
    """
    A conversation between a Student and a Company, usually regarding an offer.
    The offer can be null for a general conversation.
    """
    offre = models.ForeignKey(Offre, on_delete=models.SET_NULL, null=True, blank=True, related_name='conversations')
    etudiant = models.ForeignKey(Etudiant, on_delete=models.CASCADE, related_name='conversations')
    entreprise = models.ForeignKey(Entreprise, on_delete=models.CASCADE, related_name='conversations')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        offer_title = self.offre.titre if self.offre else "General Discussion"
        return f"Conversation about '{offer_title}' between {self.etudiant.prenom} and {self.entreprise.company}"

class Message(models.Model):
    """
    A single message within a conversation.
    """
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    sender_etudiant = models.ForeignKey(Etudiant, on_delete=models.CASCADE, null=True, blank=True, related_name='sent_messages')
    sender_entreprise = models.ForeignKey(Entreprise, on_delete=models.CASCADE, null=True, blank=True, related_name='sent_messages')
    content = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        sender = self.sender_etudiant if self.sender_etudiant else self.sender_entreprise
        return f"Message from {sender} at {self.timestamp}"

    def clean(self):
        # Ensure that exactly one sender is set
        if self.sender_etudiant and self.sender_entreprise:
            raise ValidationError("A message cannot have two senders.")
        if not self.sender_etudiant and not self.sender_entreprise:
            raise ValidationError("A message must have a sender.")

class Post(models.Model):
    """
    Publication de la communauté.

    Un post est créé puis commenté de manière autonome : il n'est rattaché à
    aucune offre. Les fils de discussion lui sont liés via ``Comment.post``.
    """

    titre = models.CharField(max_length=200)
    contenu = models.TextField()
    auteur_etudiant = models.ForeignKey(
        Etudiant, on_delete=models.CASCADE, null=True, blank=True, related_name='posts'
    )
    auteur_entreprise = models.ForeignKey(
        Entreprise, on_delete=models.CASCADE, null=True, blank=True, related_name='posts'
    )
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date_creation', '-id']

    def __str__(self):
        return self.titre

    @property
    def auteur(self):
        return self.auteur_etudiant or self.auteur_entreprise

    def clean(self):
        if bool(self.auteur_etudiant) == bool(self.auteur_entreprise):
            raise ValidationError('Un post doit avoir exactement un auteur.')
        if not (self.titre or '').strip():
            raise ValidationError('Le titre du post ne peut pas être vide.')
        if not (self.contenu or '').strip():
            raise ValidationError('Le contenu du post ne peut pas être vide.')

    def save(self, *args, **kwargs):
        self.clean()
        return super().save(*args, **kwargs)


class Comment(models.Model):
    """
    Fil de discussion hiérarchique rattaché à un post de la communauté.

    La relation récursive ``parent`` permet à un commentaire de répondre à
    n'importe quel autre commentaire, sans profondeur maximale. Les réponses
    sont exposées sous la clé ``replies`` par le sérialiseur arborescent.
    """
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='commentaires')
    parent = models.ForeignKey(
        'self', on_delete=models.CASCADE, null=True, blank=True, related_name='replies'
    )
    auteur_etudiant = models.ForeignKey(
        Etudiant, on_delete=models.CASCADE, null=True, blank=True, related_name='commentaires'
    )
    auteur_entreprise = models.ForeignKey(
        Entreprise, on_delete=models.CASCADE, null=True, blank=True, related_name='commentaires'
    )
    contenu = models.TextField()
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['date_creation', 'id']
        indexes = [
            models.Index(fields=['post', 'parent']),
            models.Index(fields=['post', 'date_creation']),
        ]

    def __str__(self):
        return f"Commentaire #{self.pk} sur {self.post.titre}"

    @property
    def auteur(self):
        return self.auteur_etudiant or self.auteur_entreprise

    @property
    def profondeur(self):
        """Profondeur réelle dans l'arbre, quelle que soit la profondeur d'imbrication."""
        depth = 0
        current = self.parent
        seen = set()
        while current and current.pk not in seen:
            depth += 1
            seen.add(current.pk)
            current = current.parent
        return depth

    def is_descendant(self, candidate):
        """Vrai si ``candidate`` descend de ce commentaire (détection de cycles)."""
        current = candidate
        seen = set()
        while current and current.pk not in seen:
            if current.pk == self.pk:
                return True
            seen.add(current.pk)
            current = current.parent
        return False

    def clean(self):
        if bool(self.auteur_etudiant) == bool(self.auteur_entreprise):
            raise ValidationError('Un commentaire doit avoir exactement un auteur.')
        if not (self.contenu or '').strip():
            raise ValidationError('Le contenu du commentaire ne peut pas être vide.')
        if self.parent_id:
            if self.parent_id == self.pk:
                raise ValidationError('Un commentaire ne peut pas être sa propre réponse.')
            if self.parent.post_id != self.post_id:
                raise ValidationError('La réponse doit appartenir au même post.')
            if self.pk and self.is_descendant(self.parent):
                raise ValidationError(
                    'Impossible de déplacer un commentaire sous l’un de ses descendants.'
                )

    def save(self, *args, **kwargs):
        self.clean()
        return super().save(*args, **kwargs)


class Candidature(models.Model):
    STATUS_CHOICES = [
        ('En attente', 'En attente'),
        ('Étudiée', 'Étudiée'),
        ('Acceptée', 'Acceptée'),
        ('Refusée', 'Refusée'),
    ]

    offre = models.ForeignKey(Offre, on_delete=models.CASCADE, related_name='candidatures')
    etudiant = models.ForeignKey(Etudiant, on_delete=models.CASCADE, related_name='candidatures')
    competences = models.TextField(help_text="List of skills, separated by commas")
    lettre_motivation = models.TextField(blank=True, null=True)
    cv = models.FileField(upload_to='cvs/', blank=True, null=True)
    date_candidature = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='En attente')

    class Meta:
        unique_together = ('offre', 'etudiant')

    def __str__(self):
        return f"Candidature de {self.etudiant} pour {self.offre.titre}"


class DemandeCoach(models.Model):
    """Demande d'accompagnement envoyée par un visiteur ou un étudiant connecté."""

    BESOIN_CHOICES = [
        ('CV', 'Relire et améliorer mon CV'),
        ('Orientation', 'Choisir une voie / orienter ma recherche'),
        ('Offres', 'Trouver des offres adaptées à mon profil'),
        ('Entretien', 'Préparer un entretien'),
        ('Autre', 'Autre demande'),
    ]

    STATUT_CHOICES = [
        ('En attente', 'En attente'),
        ('En cours', 'En cours'),
        ('Traité', 'Traité'),
    ]

    etudiant = models.ForeignKey(
        Etudiant,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='demandes_coach',
    )
    prenom = models.CharField(max_length=100)
    nom = models.CharField(max_length=100)
    email = models.EmailField()
    telephone = models.CharField(max_length=30, blank=True)
    besoin = models.CharField(max_length=20, choices=BESOIN_CHOICES)
    message = models.TextField(help_text="Décrivez votre situation et ce que vous attendez du coach.")
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='En attente')
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date_creation']
        indexes = [
            models.Index(fields=['statut', 'date_creation']),
        ]

    def __str__(self):
        return f"Demande coach de {self.prenom} {self.nom} — {self.besoin} ({self.statut})"
