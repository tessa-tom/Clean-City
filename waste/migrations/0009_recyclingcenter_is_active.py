from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("waste", "0008_db_defaults"),
    ]

    operations = [
        migrations.AddField(
            model_name="recyclingcenter",
            name="is_active",
            field=models.BooleanField(db_default=True, default=True),
        ),
    ]
