# Migration_manuelle : les discussions ne dépendent plus des offres.
# Elles sont désormais rattachées à des posts de la communauté.

import django.db.models.deletion
from django.db import migrations, models


def link_comments_to_posts(apps, schema_editor):
    """Rattache chaque commentaire historique à un post de reprise."""
    Comment = apps.get_model('api', 'Comment')
    Post = apps.get_model('api', 'Post')

    for comment in Comment.objects.all():
        post, _ = Post.objects.get_or_create(
            titre=f"Discussion importée (offre {comment.offre_id})",
            defaults={
                'contenu': 'Fil de discussion importé depuis une offre.',
                'auteur_etudiant_id': comment.auteur_etudiant_id,
                'auteur_entreprise_id': comment.auteur_entreprise_id,
            },
        )
        comment.post = post
        comment.save(update_fields=['post'])


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0014_comment'),
    ]

    operations = [
        migrations.CreateModel(
            name='Post',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('titre', models.CharField(max_length=200)),
                ('contenu', models.TextField()),
                ('date_creation', models.DateTimeField(auto_now_add=True)),
                ('date_modification', models.DateTimeField(auto_now=True)),
                ('auteur_entreprise', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='posts', to='api.entreprise')),
                ('auteur_etudiant', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='posts', to='api.etudiant')),
            ],
            options={
                'ordering': ['-date_creation', '-id'],
            },
        ),
        migrations.AddField(
            model_name='comment',
            name='post',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='commentaires', to='api.post'),
        ),
        migrations.RunPython(link_comments_to_posts, migrations.RunPython.noop),
        migrations.RemoveIndex(model_name='comment', name='api_comment_offre_i_7a9404_idx'),
        migrations.RemoveIndex(model_name='comment', name='api_comment_offre_i_834e42_idx'),
        migrations.RemoveField(model_name='comment', name='offre'),
        migrations.AlterField(
            model_name='comment',
            name='post',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='commentaires', to='api.post'),
        ),
        migrations.AddIndex(
            model_name='comment',
            index=models.Index(fields=['post', 'parent'], name='api_comment_post_parent_idx'),
        ),
        migrations.AddIndex(
            model_name='comment',
            index=models.Index(fields=['post', 'date_creation'], name='api_comment_post_date_idx'),
        ),
    ]
