from io import BytesIO

from django.http import JsonResponse
from django.http.multipartparser import MultiPartParser
from django.forms.models import model_to_dict
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from django.db import transaction
from django.db.models import Q, Count
from django.utils.crypto import get_random_string
from django.utils.text import slugify
import hashlib
import hmac
import json
import os
import re
import secrets
from .models import Entreprise, Etudiant, Offre, Candidature, AlerteOffre, DemandeCoach
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.contrib.auth.hashers import make_password, check_password
from rest_framework import generics, serializers, status
from django.shortcuts import get_object_or_404
from .models import Conversation, Message, Comment, Post
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from .serializers import (
    ConversationListSerializer, 
    ConversationDetailSerializer, 
    ConversationCreateSerializer, 
    MessageSerializer,
    CandidatureSerializer,
    CandidatureEtudiantSerializer,
    OffreEntrepriseSerializer,
    CandidatureDetailsSerializer,
    CandidatureStatusSerializer,
    AlerteOffreSerializer,
    DemandeCoachSerializer,
    build_children_map,
    PostSerializer,
    PostWriteSerializer,
    CommentTreeSerializer,
    CommentWriteSerializer,
)
from .auth import (
    get_user_from_token, IsAuthenticated, IsConversationParticipant, IsOffreOwner,
    IsCandidatureOwner, IsCommentAuthor, IsPostAuthor, IsAuthenticatedOrReadOnly,
)
from .services.alert_dispatcher import dispatch_alerts_for_import
from rest_framework.exceptions import PermissionDenied


def health(request):
    """Sonde simple pour les outils de supervision (évite les 404 /health)."""
    return JsonResponse({'status': 'ok'})


def stats(request):
    """Chiffres clés publics, calculés à partir des données réelles."""
    if request.method != 'GET':
        return JsonResponse({'error': 'Méthode non autorisée'}, status=405)

    offres = Offre.objects.filter(
        Q(entreprise__is_approved=True) | Q(entreprise__is_scraped=True)
    ).count()
    entreprises = Entreprise.objects.filter(is_approved=True).count()
    membres = Etudiant.objects.count()

    return JsonResponse({
        'offres': offres,
        'entreprises': entreprises,
        'membres': membres,
    })


@csrf_exempt
def login(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            email = data.get('email')
            password = data.get('mot_de_passe')
            user = Entreprise.objects.filter(email=email).first() or Etudiant.objects.filter(email=email).first()
            if user and check_password(password, user.mot_de_passe):
                if isinstance(user, Entreprise):
                    if not user.is_approved:
                        return JsonResponse({'error': "Votre entreprise n'a pas encore été approuvée."}, status=403)
                    token = secrets.token_hex(20)
                    user.token = token
                    user.save()
                    company_data = model_to_dict(user, fields=['company', 'logo_url', 'website_link', 'creation_year'])
                    company_data['user_type'] = 'entreprise'
                    company_data['token'] = token
                    return JsonResponse(company_data, status=200)
                else:
                    token = secrets.token_hex(20)
                    user.token = token
                    user.save()
                    return JsonResponse({'message': 'Connexion réussie !', 'user_type': 'etudiant', 'token': token}, status=200)
            else:
                return JsonResponse({'error': 'Email ou mot de passe incorrect.'}, status=400)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
    return JsonResponse({'error': 'Méthode non autorisée'}, status=405)

def format_phone(data):
    """Construit le numéro affiché à partir de l'indicatif et du numéro saisis."""
    phone = str(data.get('phone') or data.get('phone_number') or '').strip()
    dial = str(data.get('dialCode') or data.get('dial_code') or '').strip()
    if not phone:
        return None
    if dial and not phone.startswith('+'):
        return f'{dial} {phone}'.strip()
    return phone


def verifier_champs(data, champs):
    """Renvoie un message lisible si un champ obligatoire est vide."""
    for key, label in champs:
        if not str(data.get(key, '') or '').strip():
            return f"Le champ « {label} » est obligatoire."
    return None


@csrf_exempt
def register_entreprise(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            erreur = verifier_champs(data, [
                ('firstName', 'Prénom'),
                ('lastName', 'Nom'),
                ('email', 'Email'),
                ('jobTitle', 'Fonction'),
                ('company', 'Nom de l’entreprise'),
                ('companySize', 'Taille de l’entreprise'),
                ('industry', 'Secteur d’activité'),
                ('mot_de_passe', 'Mot de passe'),
            ])
            if erreur:
                return JsonResponse({'error': erreur}, status=400)
            new_entreprise = Entreprise.objects.create(
                first_name=data['firstName'],
                last_name=data['lastName'],
                email=data['email'],
                phone_number=format_phone(data),
                job_title=data['jobTitle'],
                company=data['company'],
                company_size=data['companySize'],
                industry=data['industry'],
                how_did_you_hear=data.get('howDidYouHear', ''),
                mot_de_passe=make_password(data['mot_de_passe'])
            )
            subject = f"Nouvelle inscription d'entreprise : {data['company']}"
            message_body = f"Détails : {data}"
            try:
                send_mail(subject, message_body, 'noreply@stageup.com', ['contact@stageup.com'], fail_silently=False)
            except Exception as e:
                print(f"Erreur lors de l'envoi de l'e-mail : {e}")
            return JsonResponse({'message': 'Entreprise enregistrée avec succès !'}, status=201)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
    return JsonResponse({'error': 'Méthode non autorisée'}, status=405)

@csrf_exempt
def register_etudiant(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            erreur = verifier_champs(data, [
                ('nom', 'Nom'),
                ('prenom', 'Prénom'),
                ('email', 'Email'),
                ('mot_de_passe', 'Mot de passe'),
            ])
            if erreur:
                return JsonResponse({'error': erreur}, status=400)
            new_etudiant = Etudiant.objects.create(
                nom=data['nom'],
                prenom=data['prenom'],
                email=data['email'],
                phone_number=format_phone(data),
                mot_de_passe=make_password(data['mot_de_passe']),
                date_naissance=data.get('date_naissance'),
                niveau_etude=data.get('niveau_etude', '')
            )
            return JsonResponse({'message': 'Étudiant enregistré avec succès !'}, status=201)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
    return JsonResponse({'error': 'Méthode non autorisée'}, status=405)

def get_approved_entreprises(request):
    if request.method == 'GET':
        entreprises = Entreprise.objects.filter(is_approved=True, is_scraped=False).values('id', 'company', 'industry', 'company_size', 'logo_url', 'website_link', 'creation_year', 'description')
        data = list(entreprises)
        print(f"DEBUG: Données retournées par get_approved_entreprises : {data}")
        return JsonResponse(data, safe=False)
    return JsonResponse({'error': 'Méthode non autorisée'}, status=405)

@csrf_exempt
def offre_list_create(request):
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return JsonResponse({'error': 'Token d\'authentification manquant.'}, status=401)
    token = auth_header.split(' ')[1]
    try:
        entreprise = Entreprise.objects.get(token=token)
    except Entreprise.DoesNotExist:
        return JsonResponse({'error': 'Token invalide.'}, status=401)

    if request.method == 'GET':
        offres = Offre.objects.filter(entreprise=entreprise)
        data = [model_to_dict(offre) for offre in offres]
        return JsonResponse(data, safe=False)

    elif request.method == 'POST':
        try:
            data = json.loads(request.body)
            new_offre = Offre.objects.create(
                entreprise=entreprise,
                type_offre=data['type_offre'],
                titre=data['titre'],
                description=data['description']
            )
            return JsonResponse(model_to_dict(new_offre), status=201)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
    return JsonResponse({'error': 'Méthode non autorisée'}, status=405)

@csrf_exempt
def offre_detail(request, offre_id):
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return JsonResponse({'error': 'Token d\'authentification manquant.'}, status=401)
    token = auth_header.split(' ')[1]
    try:
        entreprise = Entreprise.objects.get(token=token)
    except Entreprise.DoesNotExist:
        return JsonResponse({'error': 'Token invalide.'}, status=401)

    try:
        offre = Offre.objects.get(id=offre_id, entreprise=entreprise)
    except Offre.DoesNotExist:
        return JsonResponse({'error': "Offre non trouvée ou vous n'avez pas la permission."}, status=404)

    if request.method == 'PUT':
        try:
            data = json.loads(request.body)
            offre.titre = data.get('titre', offre.titre)
            offre.description = data.get('description', offre.description)
            offre.type_offre = data.get('type_offre', offre.type_offre)
            offre.save()
            return JsonResponse(model_to_dict(offre), status=200)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)

    elif request.method == 'DELETE':
        offre.delete()
        return JsonResponse({'message': 'Offre supprimée avec succès'}, status=204)
    
    return JsonResponse({'error': 'Méthode non autorisée'}, status=405)

# ---------------------------------------------------------------------------
# Photo de profil
# ---------------------------------------------------------------------------
# Formats et taille vérifiés à la main pour éviter une dépendance à Pillow
# (le projet n'utilise que des FileField, dont celui des CV).

PHOTO_TYPES_AUTORISES = {'image/jpeg', 'image/png', 'image/webp', 'image/gif'}
PHOTO_EXTENSIONS_AUTORISEES = ('.jpg', '.jpeg', '.png', '.webp', '.gif')
PHOTO_TAILLE_MAX = 5 * 1024 * 1024


def donnees_profil(request):
    """Retourne (données, fichier) depuis un corps JSON ou multipart/form-data."""
    if request.content_type and request.content_type.startswith('multipart/form-data'):
        # Django 5.x ne remplit request.POST/FILES que pour POST : on parse le
        # corps du PUT avec le même parseur, sans changer de endpoint.
        parser = MultiPartParser(
            META=request.META,
            input_data=BytesIO(request.body),
            upload_handlers=request.upload_handlers,
            encoding=request.encoding,
        )
        post, files = parser.parse()
        return {key: value for key, value in post.items()}, files.get('photo_profil')
    return json.loads(request.body or b'{}'), None


def valider_photo(uploaded):
    if uploaded.content_type not in PHOTO_TYPES_AUTORISES:
        raise ValueError('Format d’image non pris en charge (JPG, PNG, WebP ou GIF).')
    extension = os.path.splitext(uploaded.name)[1].lower()
    if extension not in PHOTO_EXTENSIONS_AUTORISEES:
        raise ValueError('Extension d’image non prise en charge.')
    if uploaded.size > PHOTO_TAILLE_MAX:
        raise ValueError('L’image ne doit pas dépasser 5 Mo.')


def appliquer_photo(instance, data, uploaded):
    """Remplace ou supprime la photo selon les données reçues."""
    remove = str(data.get('remove_photo', '')).lower() in ('1', 'true', 'yes')
    if remove and instance.photo_profil:
        instance.photo_profil.delete(save=False)
        instance.photo_profil = None
    if uploaded:
        valider_photo(uploaded)
        if instance.photo_profil and instance.photo_profil.name != uploaded.name:
            instance.photo_profil.delete(save=False)
        instance.photo_profil = uploaded


def photo_url(instance):
    return instance.photo_profil.url if instance.photo_profil else None


@csrf_exempt
def entreprise_profile(request):
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return JsonResponse({'error': 'Token manquant.'}, status=401)
    token = auth_header.split(' ')[1]
    try:
        entreprise = Entreprise.objects.get(token=token)
    except Entreprise.DoesNotExist:
        return JsonResponse({'error': 'Token invalide.'}, status=401)

    champs_profil = ['id', 'company', 'email', 'phone_number', 'logo_url', 'website_link', 'creation_year', 'description']

    if request.method == 'GET':
        data = model_to_dict(entreprise, fields=champs_profil)
        data['photo_profil'] = photo_url(entreprise)
        return JsonResponse(data)

    elif request.method == 'PUT':
        try:
            data, uploaded = donnees_profil(request)
            entreprise.logo_url = data.get('logo_url', entreprise.logo_url)
            entreprise.website_link = data.get('website_link', entreprise.website_link)
            creation_year = data.get('creation_year')
            if creation_year is not None:
                entreprise.creation_year = creation_year if creation_year != '' else None
            entreprise.company = data.get('company', entreprise.company)
            entreprise.description = data.get('description', entreprise.description)
            if 'phone_number' in data:
                entreprise.phone_number = data['phone_number'] or None
            appliquer_photo(entreprise, data, uploaded)
            entreprise.save()
            updated = model_to_dict(entreprise, fields=champs_profil)
            updated['photo_profil'] = photo_url(entreprise)
            return JsonResponse(updated)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
            
    return JsonResponse({'error': 'Méthode non autorisée'}, status=405)

def get_offre_detail(request, offre_id):
    if request.method == 'GET':
        try:
            offre = Offre.objects.select_related('entreprise').filter(
                Q(entreprise__is_approved=True) | Q(entreprise__is_scraped=True)
            ).get(id=offre_id)
            entreprise = offre.entreprise
            
            offre_data = model_to_dict(offre)
            offre_data['location'] = offre.location
            offre_data['country'] = offre.country
            offre_data['sector'] = offre.sector or entreprise.industry
            offre_data['salary'] = offre.salary
            offre_data['duration'] = offre.duration
            offre_data['date_publication'] = (
                offre.date_publication.isoformat() if offre.date_publication else None
            )
            offre_data['date_creation'] = offre.date_creation.isoformat()
            offre_data['source_key'] = offre.source_key
            entreprise_data = {
                'id': entreprise.id,
                'company': entreprise.company,
                'logo_url': entreprise.logo_url,
                'website_link': entreprise.website_link,
                'creation_year': entreprise.creation_year,
                'company_size': entreprise.company_size,
                'industry': offre.sector or entreprise.industry,
                'description': entreprise.description or 'Annonce importée depuis une source externe.',
                'is_scraped': entreprise.is_scraped,
            }
            
            data = {
                'offre': offre_data,
                'entreprise': entreprise_data
            }
            
            return JsonResponse(data)
        except Offre.DoesNotExist:
            return JsonResponse({'error': 'Offre non trouvée ou non publiée.'}, status=404)
    return JsonResponse({'error': 'Méthode non autorisée'}, status=405)

def get_public_offres(request):
    if request.method == 'GET':
        offres = Offre.objects.filter(
            Q(entreprise__is_approved=True) | Q(entreprise__is_scraped=True)
        ).select_related('entreprise').order_by('-date_creation')
        data = []
        for offre in offres:
            resume = re.sub(r'\s+', ' ', (offre.description or '')).strip()
            if len(resume) > 180:
                resume = resume[:177].rsplit(' ', 1)[0] + '…'
            data.append({
                'id': offre.id,
                'title': offre.titre,
                'company': offre.entreprise.company,
                'location': offre.location or 'À distance',
                'country': offre.country or 'International',
                'type': offre.type_offre,
                'sector': offre.sector or offre.entreprise.industry,
                'resume': resume,
                'description': offre.description,
                'salary': offre.salary,
                'duration': offre.duration,
                'date_creation': offre.date_creation.date().isoformat(),
                'date_publication': (
                    offre.date_publication.isoformat() if offre.date_publication else None
                ),
                'source_name': offre.source_name,
                'source_url': offre.source_url,
                'source_key': offre.source_key,
                'is_scraped': offre.is_scraped,
            })
        return JsonResponse(data, safe=False)
    return JsonResponse({'error': 'Méthode non autorisée'}, status=405)


@csrf_exempt
def import_offres(request):
    """Endpoint privé utilisé par le scraper pour alimenter la plateforme."""
    if request.method != 'POST':
        return JsonResponse({'error': 'Méthode non autorisée'}, status=405)

    expected_key = getattr(settings, 'SCRAPER_API_KEY', '')
    provided_key = request.headers.get('X-Scraper-Key', '')
    if not expected_key or not hmac.compare_digest(provided_key, expected_key):
        return JsonResponse({'error': 'Clé API du scraper invalide ou non configurée.'}, status=403)

    try:
        payload = json.loads(request.body)
        offres_data = payload.get('offres', [])
        if not isinstance(offres_data, list):
            raise ValueError('Le champ "offres" doit être une liste.')
        if len(offres_data) > 500:
            raise ValueError('Lot trop volumineux (500 offres maximum par envoi).')

        created = updated = skipped = 0
        created_ids = []
        allowed_types = [choice[0] for choice in Offre.TYPE_CHOICES]
        entreprises_cache = {}

        with transaction.atomic():
            for item in offres_data:
                if not isinstance(item, dict):
                    skipped += 1
                    continue

                titre = str(item.get('titre') or '').strip()[:255]
                description = str(item.get('description') or '').strip()
                if len(titre) < 4 or len(description) < 10:
                    skipped += 1
                    continue

                company = str(item.get('entreprise') or 'Annonce externe').strip()[:255]
                company_slug = slugify(company)[:40] or 'source'
                company_hash = hashlib.sha1(company.lower().encode('utf-8')).hexdigest()[:8]
                email = f'scraper-{company_slug}-{company_hash}@stageup.local'

                entreprise = entreprises_cache.get(email)
                if entreprise is None:
                    entreprise, _ = Entreprise.objects.get_or_create(
                        email=email,
                        defaults={
                            'first_name': 'Équipe',
                            'last_name': 'Recrutement',
                            'job_title': 'Recruteur',
                            'company': company,
                            'company_size': 'Non renseigné',
                            'industry': str(item.get('sector') or 'Divers')[:100],
                            'mot_de_passe': make_password(get_random_string(32)),
                            'is_approved': True,
                            'is_scraped': True,
                        },
                    )
                    entreprises_cache[email] = entreprise

                type_offre = str(item.get('type_offre') or 'Stage').strip()
                if type_offre not in allowed_types:
                    match = next((t for t in allowed_types if t.lower() == type_offre.lower()), None)
                    type_offre = match or 'Stage'

                source_url = str(item.get('source_url') or '').strip()[:500] or None
                if source_url and not source_url.lower().startswith(('http://', 'https://')):
                    source_url = None
                source_key = str(item.get('source_key') or '').strip()[:64]
                if not source_key:
                    source_key = hashlib.sha1(
                        f"{company}|{titre}|{source_url}".encode('utf-8')
                    ).hexdigest()[:16]

                date_publication = str(item.get('date_publication') or '').strip()
                if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', date_publication):
                    date_publication = None

                defaults = {
                    'entreprise': entreprise,
                    'type_offre': type_offre,
                    'titre': titre,
                    'description': description,
                    'location': str(item.get('location') or '')[:255] or None,
                    'country': str(item.get('country') or '')[:100] or None,
                    'sector': str(item.get('sector') or '')[:100] or None,
                    'salary': str(item.get('salary') or '')[:100] or None,
                    'duration': str(item.get('duration') or '')[:100] or None,
                    'date_publication': date_publication,
                    'source_name': str(item.get('source_name') or '')[:255] or None,
                    'source_url': source_url,
                    'is_scraped': True,
                }

                offre, was_created = Offre.objects.update_or_create(
                    source_key=source_key,
                    defaults=defaults,
                )
                if was_created:
                    created += 1
                    created_ids.append(offre.pk)
                else:
                    updated += 1

        # Les alertes sont envoyées après commit : l'import reste atomique et
        # une panne email ne peut jamais faire échouer le scrape.
        if created_ids and getattr(settings, 'ALERTE_NOTIFY_ON_IMPORT', True):
            transaction.on_commit(lambda: dispatch_alerts_for_import(created_ids))

        return JsonResponse({
            'created': created,
            'updated': updated,
            'skipped': skipped,
            'total': len(offres_data),
        })

    except Exception as error:
        return JsonResponse({'error': str(error)}, status=400)


# --------------------------------------------------------------------------- #
# Alertes d'offres — abonnements de l'étudiant connecté
# --------------------------------------------------------------------------- #

def _alerte_utilisateur_etudiant(request):
    """Garde-fou partagé : seuls les étudiants peuvent gérer des alertes."""
    if getattr(request, 'user_type', None) != 'etudiant':
        return Response(
            {'error': 'Seuls les étudiants peuvent gérer des alertes d\'offres.'},
            status=status.HTTP_403_FORBIDDEN,
        )
    return None


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def liste_alertes(request):
    refus = _alerte_utilisateur_etudiant(request)
    if refus:
        return refus

    if request.method == 'GET':
        serializer = AlerteOffreSerializer(request.user.alertes.all(), many=True)
        return Response(serializer.data)

    donnees = request.data.copy()
    donnees.setdefault('email', request.user.email)
    serializer = AlerteOffreSerializer(data=donnees)
    if serializer.is_valid():
        serializer.save(etudiant=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def detail_alerte(request, alerte_id):
    refus = _alerte_utilisateur_etudiant(request)
    if refus:
        return refus

    alerte = get_object_or_404(AlerteOffre, pk=alerte_id, etudiant=request.user)

    if request.method == 'GET':
        return Response(AlerteOffreSerializer(alerte).data)

    if request.method == 'DELETE':
        alerte.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    serializer = AlerteOffreSerializer(alerte, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# --------------------------------------------------------------------------- #
# Accompagnement par un coach — demande publique
# --------------------------------------------------------------------------- #

@api_view(['POST'])
def demander_coach(request):
    """Enregistre une demande d'accompagnement, même pour un visiteur anonyme."""
    donnees = request.data.copy()
    utilisateur, type_utilisateur = get_user_from_token(request)

    # Un étudiant connecté n'a pas à ressaisir ses coordonnées.
    if type_utilisateur == 'etudiant':
        if utilisateur.prenom and not donnees.get('prenom'):
            donnees['prenom'] = utilisateur.prenom
        if utilisateur.nom and not donnees.get('nom'):
            donnees['nom'] = utilisateur.nom
        if utilisateur.email and not donnees.get('email'):
            donnees['email'] = utilisateur.email
        if utilisateur.phone_number and not donnees.get('telephone'):
            donnees['telephone'] = utilisateur.phone_number

    serializer = DemandeCoachSerializer(data=donnees)
    if serializer.is_valid():
        serializer.save(etudiant=utilisateur if type_utilisateur == 'etudiant' else None)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


def get_entreprise_detail(request, entreprise_id):
    try:
        entreprise = Entreprise.objects.filter(
            Q(is_approved=True) | Q(is_scraped=True)
        ).get(id=entreprise_id)
        # Exclure les champs sensibles comme le mot de passe et le token
        data = model_to_dict(entreprise, fields=['company', 'industry', 'company_size', 'email', 'phone_number', 'first_name', 'last_name', 'job_title', 'description', 'logo_url', 'website_link', 'creation_year'])
        return JsonResponse(data)
    except Entreprise.DoesNotExist:
        return JsonResponse({'error': 'Entreprise non trouvée ou non approuvée.'}, status=404)

def get_offers_by_entreprise(request, entreprise_id):
    if request.method == 'GET':
        print(f"DEBUG: Appel de get_offers_by_entreprise pour entreprise_id={entreprise_id}")
        try:
            # S'assurer que l'entreprise existe et est approuvée
            entreprise = Entreprise.objects.filter(
                Q(is_approved=True) | Q(is_scraped=True)
            ).get(id=entreprise_id)
            offres = Offre.objects.filter(entreprise=entreprise)
            print(f"DEBUG: {offres.count()} offres trouvées pour l'entreprise {entreprise.company}")
            data = []
            for offre in offres:
                            data.append({
                                'id': offre.id,
                                'titre': offre.titre,
                                'type_offre': offre.type_offre,
                                'description': offre.description,
                                'date_creation': offre.date_creation.strftime('%Y-%m-%d %H:%M:%S') # Formater la date et l'heure
                            })
            print(f"DEBUG: Données retournées : {data}")
            return JsonResponse(data, safe=False)
        except Entreprise.DoesNotExist:
            print(f"DEBUG: Entreprise non trouvée ou non approuvée pour entreprise_id={entreprise_id}")
            return JsonResponse({'error': 'Entreprise non trouvée ou non approuvée.'}, status=404)
        except Exception as e:
            print(f"DEBUG: Erreur dans get_offers_by_entreprise : {e}")
            return JsonResponse({'error': str(e)}, status=400)
    return JsonResponse({'error': 'Méthode non autorisée'}, status=405)

@csrf_exempt
def etudiant_profile(request):
    # D'abord, authentifier l'utilisateur via le token
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return JsonResponse({'error': 'Token d\'authentification manquant.'}, status=401)
    
    token = auth_header.split(' ')[1]
    try:
        etudiant = Etudiant.objects.get(token=token)
    except Etudiant.DoesNotExist:
        return JsonResponse({'error': 'Token invalide ou utilisateur non trouvé.'}, status=401)

    champs_profil = ['id', 'nom', 'prenom', 'email', 'phone_number', 'date_naissance', 'niveau_etude']

    if request.method == 'GET':
        # Retourner les données actuelles de l'étudiant, en incluant l'ID
        data = model_to_dict(etudiant, fields=champs_profil)
        data['photo_profil'] = photo_url(etudiant)
        return JsonResponse(data)

    elif request.method == 'PUT':
        try:
            data, uploaded = donnees_profil(request)
            # Mettre à jour les champs
            etudiant.nom = data.get('nom', etudiant.nom)
            etudiant.prenom = data.get('prenom', etudiant.prenom)
            etudiant.email = data.get('email', etudiant.email)
            if 'phone_number' in data:
                etudiant.phone_number = data['phone_number'] or None
            if 'date_naissance' in data:
                etudiant.date_naissance = data['date_naissance'] or None
            etudiant.niveau_etude = data.get('niveau_etude', etudiant.niveau_etude)
            
            if 'mot_de_passe' in data and data['mot_de_passe']:
                etudiant.mot_de_passe = make_password(data['mot_de_passe'])

            appliquer_photo(etudiant, data, uploaded)
            etudiant.save()
            # Retourner les données mises à jour, incluant l'ID
            updated_data = model_to_dict(etudiant, fields=champs_profil)
            updated_data['photo_profil'] = photo_url(etudiant)
            return JsonResponse(updated_data)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
            
    return JsonResponse({'error': 'Méthode non autorisée'}, status=405)

class ConversationListCreateAPIView(generics.ListCreateAPIView):
    """
    List all conversations for the current user or create a new one.
    """
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return ConversationCreateSerializer
        return ConversationListSerializer

    def get_serializer_context(self):
        """
        Extra context provided to the serializer class.
        """
        return {
            'request': self.request,
            'format': self.format_kwarg,
            'view': self
        }

    def get_queryset(self):
        user = self.request.user
        user_type = self.request.user_type

        if user_type == 'etudiant':
            return Conversation.objects.filter(etudiant=user).select_related('entreprise', 'offre')
        elif user_type == 'entreprise':
            return Conversation.objects.filter(entreprise=user).select_related('etudiant', 'offre')
        return Conversation.objects.none()

    def perform_create(self, serializer):
        user = self.request.user
        user_type = self.request.user_type
        
        if user_type != 'etudiant':
            raise PermissionDenied("Seules les étudiants peuvent initier une conversation de cette manière.")
        
        # The serializer's validate method now handles the logic.
        # We just need to save it with the student.
        serializer.save(etudiant=user)


class ConversationDetailView(generics.RetrieveAPIView):
    """
    Retrieve the details of a single conversation.
    """
    queryset = Conversation.objects.all()
    serializer_class = ConversationDetailSerializer
    permission_classes = [IsAuthenticated, IsConversationParticipant]


class MessageListCreateAPIView(generics.ListCreateAPIView):
    """
    List all messages in a conversation or create a new message.
    """
    serializer_class = MessageSerializer
    permission_classes = [IsAuthenticated] # We'll do a manual participant check

    def get_queryset(self):
        conversation_id = self.kwargs['conversation_id']
        return Message.objects.filter(conversation_id=conversation_id).order_by('timestamp')

    def perform_create(self, serializer):
        conversation_id = self.kwargs['conversation_id']
        try:
            conversation = Conversation.objects.get(id=conversation_id)
        except Conversation.DoesNotExist:
            raise serializers.ValidationError("Conversation not found.")

        # Check if the user is a participant
        user = self.request.user
        user_type = self.request.user_type
        if not (conversation.etudiant == user or conversation.entreprise == user):
            raise PermissionDenied("You are not a participant in this conversation.")

        # Set the sender based on the user type
        if user_type == 'etudiant':
            serializer.save(conversation=conversation, sender_etudiant=user)
        elif user_type == 'entreprise':
            serializer.save(conversation=conversation, sender_entreprise=user)
        else:
            raise serializers.ValidationError("Invalid user type for sending a message.")

class CandidatureCreateAPIView(generics.CreateAPIView):
    """
    API endpoint for creating a new candidature (application).
    Only authenticated students can apply.
    """
    serializer_class = CandidatureSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        user = self.request.user
        user_type = self.request.user_type

        if user_type != 'etudiant':
            raise PermissionDenied("Seuls les étudiants peuvent postuler.")

        serializer.save(etudiant=user)

@api_view(['GET'])
def get_etudiant_candidatures(request):
    """
    API endpoint to get all applications for the currently logged-in student.
    """
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return Response({'error': "Token d'authentification manquant."}, status=401)
    
    token = auth_header.split(' ')[1]
    try:
        etudiant = Etudiant.objects.get(token=token)
    except Etudiant.DoesNotExist:
        return Response({'error': 'Token invalide ou utilisateur non trouvé.'}, status=401)

    candidatures = Candidature.objects.filter(etudiant=etudiant).order_by('-date_candidature')
    serializer = CandidatureEtudiantSerializer(candidatures, many=True)
    return Response(serializer.data)

@api_view(['GET'])
def get_entreprise_offres(request):
    """
    API endpoint to get all offers for the currently logged-in company,
    with a count of candidates for each.
    """
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return Response({'error': "Token d'authentification manquant."}, status=401)
    
    token = auth_header.split(' ')[1]
    try:
        entreprise = Entreprise.objects.get(token=token)
    except Entreprise.DoesNotExist:
        return Response({'error': 'Token invalide ou utilisateur non trouvé.'}, status=401)

    offres = Offre.objects.filter(entreprise=entreprise).prefetch_related('candidatures').order_by('-date_creation')
    serializer = OffreEntrepriseSerializer(offres, many=True)
    return Response(serializer.data)

class CandidatureListView(generics.ListAPIView):
    """
    API endpoint to list all candidatures for a specific offer.
    Only the company that owns the offer can access this list.
    """
    serializer_class = CandidatureDetailsSerializer
    permission_classes = [IsAuthenticated, IsOffreOwner]

    def get_queryset(self):
        offre_id = self.kwargs['offre_id']
        return Candidature.objects.filter(offre_id=offre_id).select_related('etudiant').order_by('-date_candidature')

class CandidatureStatusUpdateView(generics.UpdateAPIView):
    """
    API endpoint to update the status of a candidature.
    Only the company that owns the offer can update the status.
    """
    queryset = Candidature.objects.all()
    serializer_class = CandidatureStatusSerializer
    permission_classes = [IsAuthenticated, IsCandidatureOwner]
    http_method_names = ['patch']


# --------------------------------------------------------------------------- #
# Communauté : posts et fil de discussion hiérarchique (indépendant des offres)
# --------------------------------------------------------------------------- #

def posts_queryset():
    """Posts récents, avec auteur et nombre de commentaires préchargés."""
    return (
        Post.objects.select_related('auteur_etudiant', 'auteur_entreprise')
        .annotate(comment_count=Count('commentaires'))
        .order_by('-date_creation', '-id')
    )


def comments_for_post(post_id):
    """Une seule requête plate, avec les auteurs préchargés pour l'arbre entier."""
    return (
        Comment.objects.filter(post_id=post_id)
        .select_related('auteur_etudiant', 'auteur_entreprise')
        .order_by('date_creation', 'id')
    )


class AuthorMixin:
    """Injecte l'auteur issu du token Bearer dans le post ou le commentaire créé."""

    def _author_fields(self):
        user = self.request.user
        if self.request.user_type == 'etudiant':
            return {'auteur_etudiant': user}
        if self.request.user_type == 'entreprise':
            return {'auteur_entreprise': user}
        raise serializers.ValidationError('Type d’auteur invalide.')

    def perform_create(self, serializer):
        try:
            serializer.save(**self._author_fields())
        except DjangoValidationError as error:
            raise serializers.ValidationError(error.messages)


class PostListCreateAPIView(AuthorMixin, generics.ListCreateAPIView):
    """
    GET  /api/posts/  -> posts de la communauté (lecture publique)
    POST /api/posts/  -> créer un post (authentifié)
    """

    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_serializer_class(self):
        return PostWriteSerializer if self.request.method == 'POST' else PostSerializer

    def get_queryset(self):
        return posts_queryset()

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return Response(
            PostSerializer(serializer.instance).data,
            status=status.HTTP_201_CREATED,
        )


class PostDetailAPIView(AuthorMixin, generics.RetrieveUpdateDestroyAPIView):
    """GET /api/posts/<pk>/ ; PATCH/DELETE réservés à l'auteur."""

    queryset = posts_queryset()
    permission_classes = [IsAuthenticatedOrReadOnly, IsPostAuthor]
    http_method_names = ['get', 'patch', 'delete', 'head', 'options']

    def get_serializer_class(self):
        if self.request.method in ('PATCH', 'PUT'):
            return PostWriteSerializer
        return PostSerializer

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        try:
            self.perform_update(serializer)
        except DjangoValidationError as error:
            raise serializers.ValidationError(error.messages)
        return Response(PostSerializer(serializer.instance).data)


class CommentListCreateAPIView(AuthorMixin, generics.ListCreateAPIView):
    """
    GET  /api/posts/<post_id>/commentaires/       -> arbre complet du post
         /api/posts/<post_id>/commentaires/?parent=<id> -> réponses directes à <id>
    POST /api/posts/<post_id>/commentaires/       -> commentaire ou réponse (parent)
    """
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_serializer_class(self):
        return CommentWriteSerializer if self.request.method == 'POST' else CommentTreeSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['children_map'] = build_children_map(
            comments_for_post(self.kwargs['post_id'])
        )
        return context

    def get_queryset(self):
        queryset = comments_for_post(self.kwargs['post_id'])
        parent_id = self.request.query_params.get('parent')
        if parent_id in (None, ''):
            return queryset.filter(parent__isnull=True)
        if not parent_id.isdigit():
            raise serializers.ValidationError({'parent': 'Identifiant invalide.'})
        return queryset.filter(parent_id=int(parent_id))

    def create(self, request, *args, **kwargs):
        # Le post vient de l'URL : il est injecté avant validation afin
        # qu'une incohérence avec le parent renvoie un 400.
        data = request.data.copy()
        data['post'] = self.kwargs['post_id']
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)

        context = self.get_serializer_context()
        return Response(
            CommentTreeSerializer(serializer.instance, context=context).data,
            status=status.HTTP_201_CREATED,
        )


class CommentDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    /api/commentaires/<pk>/  -> commentaire avec tous ses descendants
    PATCH  /api/commentaires/<pk>/  -> édition et/ou ré-attachement (parent)
    DELETE /api/commentaires/<pk>/  -> suppression du commentaire et de son sous-arbre
    """
    queryset = Comment.objects.select_related('auteur_etudiant', 'auteur_entreprise').all()
    permission_classes = [IsAuthenticatedOrReadOnly, IsCommentAuthor]
    http_method_names = ['get', 'patch', 'delete', 'head', 'options']

    def get_serializer_class(self):
        if self.request.method in ('PATCH', 'PUT'):
            return CommentWriteSerializer
        return CommentTreeSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        comment = self.get_object()
        context['children_map'] = build_children_map(comments_for_post(comment.post_id))
        return context

    def perform_update(self, serializer):
        try:
            serializer.save()
        except DjangoValidationError as error:
            raise serializers.ValidationError(error.messages)

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        context = self.get_serializer_context()
        return Response(CommentTreeSerializer(instance, context=context).data)


class CommentReplyCreateAPIView(AuthorMixin, generics.CreateAPIView):
    """POST /api/commentaires/<parent_id>/replies/ -> réponse imbriquée au parent."""

    serializer_class = CommentWriteSerializer
    permission_classes = [IsAuthenticated]

    def create(self, request, *args, **kwargs):
        parent = get_object_or_404(Comment, pk=self.kwargs['parent_id'])
        data = request.data.copy()
        data['parent'] = parent.pk
        data['post'] = parent.post_id

        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)

        comment = serializer.instance
        context = self.get_serializer_context()
        context['children_map'] = build_children_map(comments_for_post(comment.post_id))
        return Response(
            CommentTreeSerializer(comment, context=context).data,
            status=status.HTTP_201_CREATED,
        )