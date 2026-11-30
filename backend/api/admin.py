from django.contrib import admin
from .models import AlerteEnvoi, AlerteOffre, DemandeCoach, Entreprise, Etudiant, Post, Comment


class PostAdmin(admin.ModelAdmin):
    list_display = ('id', 'titre', 'auteur', 'date_creation')
    search_fields = ('titre', 'contenu')


class CommentAdmin(admin.ModelAdmin):
    list_display = ('id', 'post', 'parent', 'auteur', 'date_creation')
    list_filter = ('post', 'parent')
    search_fields = ('contenu',)


admin.site.register(Post, PostAdmin)
admin.site.register(Comment, CommentAdmin)

# Personnalisation de l'affichage pour le modèle Entreprise
class EntrepriseAdmin(admin.ModelAdmin):
    list_display = ('company', 'email', 'job_title', 'is_approved') # Colonnes à afficher
    list_filter = ('is_approved', 'industry', 'company_size') # Filtres sur le côté
    search_fields = ('company', 'email', 'first_name', 'last_name') # Barre de recherche
    actions = ['approve_entreprises'] # Action personnalisée

    def approve_entreprises(self, request, queryset):
        queryset.update(is_approved=True)
    approve_entreprises.short_description = "Approuver les entreprises sélectionnées"

# Personnalisation de l'affichage pour le modèle Etudiant
class EtudiantAdmin(admin.ModelAdmin):
    list_display = ('prenom', 'nom', 'email', 'niveau_etude')
    search_fields = ('nom', 'prenom', 'email')

# Enregistrement des modèles avec leur personnalisation
admin.site.register(Entreprise, EntrepriseAdmin)
admin.site.register(Etudiant, EtudiantAdmin)


class AlerteOffreAdmin(admin.ModelAdmin):
    list_display = ('nom', 'etudiant', 'email', 'type_offre', 'secteur', 'lieu', 'est_active', 'derniere_notification')
    list_filter = ('est_active', 'type_offre')
    search_fields = ('nom', 'email', 'mots_cles', 'etudiant__nom', 'etudiant__prenom')


class AlerteEnvoiAdmin(admin.ModelAdmin):
    list_display = ('alerte', 'offre', 'date_envoi')
    list_filter = ('date_envoi',)
    search_fields = ('alerte__nom', 'offre__titre')


admin.site.register(AlerteOffre, AlerteOffreAdmin)
admin.site.register(AlerteEnvoi, AlerteEnvoiAdmin)


class DemandeCoachAdmin(admin.ModelAdmin):
    list_display = ('id', 'prenom', 'nom', 'email', 'besoin', 'statut', 'date_creation')
    list_filter = ('statut', 'besoin', 'date_creation')
    search_fields = ('prenom', 'nom', 'email', 'message')
    readonly_fields = ('date_creation', 'date_modification')
    date_hierarchy = 'date_creation'


admin.site.register(DemandeCoach, DemandeCoachAdmin)