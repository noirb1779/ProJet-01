import json

from django.test import TestCase

from .models import Comment, Entreprise, Etudiant, Post


class CommunityTests(TestCase):
    def setUp(self):
        self.entreprise = Entreprise.objects.create(
            first_name='Équipe',
            last_name='Recrutement',
            email='recrutement@test.local',
            job_title='Recruteur',
            company='ACME Test',
            company_size='Non renseigné',
            industry='Informatique',
            mot_de_passe='temp',
            is_approved=True,
            token='token-entreprise-test',
        )
        self.etudiant = Etudiant.objects.create(
            nom='Dupont',
            prenom='Alice',
            email='alice@test.local',
            mot_de_passe='temp',
            token='token-etudiant-test',
        )
        self.autre_etudiant = Etudiant.objects.create(
            nom='Martin',
            prenom='Bob',
            email='bob@test.local',
            mot_de_passe='temp',
            token='token-bob-test',
        )
        self.post = Post.objects.create(
            titre='Conseils pour un stage en data',
            contenu='Quelles compétences mettre en avant ?',
            auteur_etudiant=self.etudiant,
        )
        self.autre_post = Post.objects.create(
            titre='Une autre discussion',
            contenu='Sujet distinct.',
            auteur_etudiant=self.etudiant,
        )
        self.auth = {'HTTP_AUTHORIZATION': 'Bearer token-etudiant-test'}

    def post_json(self, url, payload, auth=None):
        return self.client.post(
            url,
            data=json.dumps(payload),
            content_type='application/json',
            **(auth or self.auth),
        )

    def patch_json(self, url, payload, auth=None):
        return self.client.patch(
            url,
            data=json.dumps(payload),
            content_type='application/json',
            **(auth or self.auth),
        )

    def test_lecture_publique_des_posts_et_ecriture_protegee(self):
        lecture = self.client.get('/api/posts/')
        self.assertEqual(lecture.status_code, 200)
        self.assertTrue(any(
            item['id'] == self.post.pk and item['titre'] == self.post.titre
            for item in lecture.json()
        ))

        ecriture = self.client.post(
            '/api/posts/',
            data=json.dumps({'titre': 'Anonyme', 'contenu': 'Sans token'}),
            content_type='application/json',
        )
        self.assertEqual(ecriture.status_code, 403)

    def test_creation_post_auteur_injecte_depuis_le_token(self):
        response = self.post_json('/api/posts/', {
            'titre': 'Nouvelle discussion',
            'contenu': 'Contenu du post',
        })
        self.assertEqual(response.status_code, 201, response.content)
        data = response.json()
        self.assertEqual(data['auteur'], 'Alice Dupont')
        self.assertEqual(data['auteur_type'], 'etudiant')
        self.assertEqual(data['comment_count'], 0)
        self.assertEqual(Post.objects.get(pk=data['id']).auteur_etudiant, self.etudiant)

    def test_modification_et_suppression_post_reservees_a_l_auteur(self):
        url = f'/api/posts/{self.post.pk}/'
        refused = self.patch_json(
            url,
            {'contenu': 'Modifié par Bob'},
            auth={'HTTP_AUTHORIZATION': 'Bearer token-bob-test'},
        )
        self.assertEqual(refused.status_code, 403)

        accepted = self.patch_json(url, {'titre': 'Titre modifié'})
        self.assertEqual(accepted.status_code, 200)
        self.assertEqual(accepted.json()['titre'], 'Titre modifié')

        deleted = self.client.delete(url, **self.auth)
        self.assertEqual(deleted.status_code, 204)
        self.assertFalse(Post.objects.filter(pk=self.post.pk).exists())

    def test_arbre_imbrique_sans_limite_de_profondeur(self):
        url = f'/api/posts/{self.post.pk}/commentaires/'
        response = self.post_json(url, {'contenu': 'Question initiale'})
        self.assertEqual(response.status_code, 201, response.content)

        parent_id = response.json()['id']
        for depth in range(1, 6):
            response = self.post_json(
                f'/api/commentaires/{parent_id}/replies/',
                {'contenu': f'Réponse niveau {depth}'},
            )
            self.assertEqual(response.status_code, 201, response.content)
            node = response.json()
            self.assertEqual(node['profondeur'], depth)
            self.assertEqual(node['parent'], parent_id)
            parent_id = node['id']

        tree = self.client.get(url, **self.auth).json()
        self.assertEqual(len(tree), 1)
        self.assertEqual(tree[0]['auteur'], 'Alice Dupont')
        self.assertEqual(tree[0]['reply_count'], 1)

        node = tree[0]
        for depth in range(1, 6):
            self.assertEqual(len(node['replies']), 1)
            node = node['replies'][0]
            self.assertEqual(node['profondeur'], depth)
            self.assertEqual(node['contenu'], f'Réponse niveau {depth}')
        self.assertEqual(node['replies'], [])

        posts = self.client.get('/api/posts/').json()
        post = next(item for item in posts if item['id'] == self.post.pk)
        self.assertEqual(post['comment_count'], 6)

    def test_parent_doit_appartenir_au_meme_post(self):
        parent = Comment.objects.create(
            post=self.post, auteur_etudiant=self.etudiant, contenu='Sur le post 1'
        )
        response = self.post_json(
            f'/api/posts/{self.autre_post.pk}/commentaires/',
            {'contenu': 'Mauvais post', 'parent': parent.pk},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('post', response.content.decode())

    def test_cycle_interdit_lors_du_deplacement(self):
        parent = Comment.objects.create(
            post=self.post, auteur_etudiant=self.etudiant, contenu='Parent'
        )
        child = Comment.objects.create(
            post=self.post,
            auteur_etudiant=self.etudiant,
            parent=parent,
            contenu='Enfant',
        )
        response = self.patch_json(
            f'/api/commentaires/{parent.pk}/', {'parent': child.pk}
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('descendants', response.content.decode())

    def test_modification_commentaire_reservee_a_l_auteur(self):
        comment = Comment.objects.create(
            post=self.post, auteur_etudiant=self.etudiant, contenu='Mon commentaire'
        )
        response = self.patch_json(
            f'/api/commentaires/{comment.pk}/',
            {'contenu': 'Modifié par Bob'},
            auth={'HTTP_AUTHORIZATION': 'Bearer token-bob-test'},
        )
        self.assertEqual(response.status_code, 403)

    def test_lecture_publique_du_fil_et_ecriture_protegee(self):
        Comment.objects.create(
            post=self.post, auteur_etudiant=self.etudiant, contenu='Public et visible'
        )
        url = f'/api/posts/{self.post.pk}/commentaires/'

        lecture = self.client.get(url)
        self.assertEqual(lecture.status_code, 200)
        self.assertEqual(lecture.json()[0]['contenu'], 'Public et visible')

        ecriture = self.client.post(
            url, data=json.dumps({'contenu': 'Anonyme'}), content_type='application/json'
        )
        self.assertEqual(ecriture.status_code, 403)

    def test_filtre_par_parent_et_suppression_cascade(self):
        root = Comment.objects.create(
            post=self.post, auteur_etudiant=self.etudiant, contenu='Racine'
        )
        first = Comment.objects.create(
            post=self.post, auteur_etudiant=self.etudiant, parent=root, contenu='Réponse 1'
        )
        Comment.objects.create(
            post=self.post,
            auteur_etudiant=self.etudiant,
            parent=first,
            contenu='Réponse imbriquée',
        )

        response = self.client.get(
            f'/api/posts/{self.post.pk}/commentaires/?parent={root.pk}', **self.auth
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual([node['id'] for node in response.json()], [first.pk])

        response = self.client.delete(f'/api/commentaires/{root.pk}/', **self.auth)
        self.assertEqual(response.status_code, 204)
        self.assertEqual(Comment.objects.count(), 0)
