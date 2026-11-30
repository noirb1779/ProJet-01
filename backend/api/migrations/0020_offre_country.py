from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0019_etudiant_phone_number'),
    ]

    operations = [
        migrations.AddField(
            model_name='offre',
            name='country',
            field=models.CharField(blank=True, max_length=100, null=True),
        ),
    ]
