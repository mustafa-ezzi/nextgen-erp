from django.db import migrations, models
import django.db.models.deletion


def seed_nextgen_identity(apps, schema_editor):
    from accounts.identity import remap_legacy_tenant_ids

    remap_legacy_tenant_ids(apps)


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0027_money_four_decimal_places"),
        ("inventory", "0021_money_four_decimal_places"),
        ("sales", "0020_money_four_decimal_places"),
        ("purchase", "0008_money_four_decimal_places"),
    ]

    operations = [
        migrations.CreateModel(
            name="Organisation",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("code", models.CharField(max_length=50, unique=True)),
                ("name", models.CharField(max_length=255)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "ordering": ["name"],
            },
        ),
        migrations.AddField(
            model_name="dimension",
            name="organisation",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="divisions",
                to="accounts.organisation",
            ),
        ),
        migrations.AddField(
            model_name="user",
            name="company_role",
            field=models.CharField(
                blank=True,
                choices=[
                    ("SUPER_ADMIN", "Super Admin"),
                    ("GENERAL_MANAGER", "General Manager"),
                    ("DEPARTMENT_MANAGER", "Department Manager"),
                    ("EMPLOYEE", "Employee"),
                ],
                default="",
                max_length=32,
            ),
        ),
        migrations.AddField(
            model_name="user",
            name="home_division",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="home_users",
                to="accounts.dimension",
            ),
        ),
        migrations.AlterField(
            model_name="auditlog",
            name="action",
            field=models.CharField(
                choices=[
                    ("LOGIN", "Login"),
                    ("LOGOUT", "Logout"),
                    ("CREATE", "Create"),
                    ("UPDATE", "Update"),
                    ("DELETE", "Delete"),
                    ("ASSIGN_SUPER_ADMIN", "Assign Super Admin"),
                ],
                max_length=20,
            ),
        ),
        migrations.RunPython(seed_nextgen_identity, noop_reverse),
    ]
