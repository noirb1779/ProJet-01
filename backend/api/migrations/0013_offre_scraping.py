# Généré pour l'import des offres scrapées

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0012_candidature_status'),
    ]

    operations = [
        migrations.AddField(
            model_name='entreprise',
            name='is_scraped',
            field=models.BooleanField(default=False),
        ),
        migrations.AlterField(
            model_name='offre',
            name='type_offre',
            field=models.CharField(
                choices=[('Stage', 'Stage'), ('Emploi', 'Emploi'),
                         ('Alternance', 'Alternance'), ('Formation', 'Formation')],
                max_length=50,
            ),
        ),
        migrations.AddField(
            model_name='offre',
            name='location',
            field=models.CharField(blank=True, max_length=255, null=True),
        ),
        migrations.AddField(
            model_name='offre',
            name='sector',
            field=models.CharField(blank=True, max_length=100, null=True),
        ),
        migrations.AddField(
            model_name='offre',
            name='duration',
            field=models.CharField(blank=True, max_length=100, null=True),
        ),
        migrations.AddField(
            model_name='offre',
            name='salary',
            field=models.CharField(blank=True, max_length=100, null=True),
        ),
        migrations.AddField(
            model_name='offre',
            name='date_publication',
            field=models.DateField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='offre',
            name='source_name',
            field=models.CharField(blank=True, max_length=255, null=True),
        ),
        migrations.AddField(
            model_name='offre',
            name='source_url',
            field=models.URLField(blank=True, max_length=500, null=True),
        ),
        migrations.AddField(
            model_name='offre',
            name='source_key',
            field=models.CharField(blank=True, max_length=64, null=True, unique=True),
        ),
        migrations.AddField(
            model_name='offre',
            name='is_scraped',
            field=models.BooleanField(default=False),
        ),
    ]
