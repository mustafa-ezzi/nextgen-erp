"""NextGen organisation identity and legacy tenant remapping."""

from django.apps import apps
from django.db import transaction

from accounts.models import Dimension, Organisation, User

ORGANISATION_CODE = "NEXTGEN"
ORGANISATION_NAME = "NextGen Engineering Works"

NEXTGEN_CODE = "NEXTGEN_ENGINEERING"
NEXTGEN_NAME = "NextGen Engineering Works"
NEXTGEN_SKU = "NEXTGEN"

AL_ABBAS_CODE = "AL_ABBAS"
AL_ABBAS_NAME = "AL ABBAS Engineering and Steel Craft"
AL_ABBAS_SKU = "ALABBAS"

LEGACY_TENANT_MAP = {
    "SAMS_TRADERS": {
        "code": NEXTGEN_CODE,
        "name": NEXTGEN_NAME,
        "sku_code": NEXTGEN_SKU,
    },
    "AM_TRADERS": {
        "code": AL_ABBAS_CODE,
        "name": AL_ABBAS_NAME,
        "sku_code": AL_ABBAS_SKU,
    },
}

DEFAULT_DIMENSIONS = (
    {"code": NEXTGEN_CODE, "name": NEXTGEN_NAME, "sku_code": NEXTGEN_SKU},
    {"code": AL_ABBAS_CODE, "name": AL_ABBAS_NAME, "sku_code": AL_ABBAS_SKU},
)


def ensure_organisation(using_apps=None):
    organisation_model = (
        using_apps.get_model("accounts", "Organisation") if using_apps else Organisation
    )
    organisation, _ = organisation_model.objects.get_or_create(
        code=ORGANISATION_CODE,
        defaults={"name": ORGANISATION_NAME},
    )
    if organisation.name != ORGANISATION_NAME:
        organisation.name = ORGANISATION_NAME
        organisation.save(update_fields=["name", "updated_at"])
    return organisation


def _tenant_models(using_apps=None):
    registry = using_apps or apps
    models = []
    for model in registry.get_models():
        if model._meta.abstract:
            continue
        field_names = {field.name for field in model._meta.fields}
        if "tenant_id" in field_names:
            models.append(model)
    return models


def _table_exists(model):
    from django.db import connection

    return model._meta.db_table in connection.introspection.table_names()


def legacy_tenants_present():
    legacy_codes = list(LEGACY_TENANT_MAP.keys())
    if Dimension.objects.filter(code__in=legacy_codes).exists():
        return True
    return User.objects.filter(tenant_id__in=legacy_codes).exists()


def remap_legacy_tenant_ids(using_apps=None):
    """Rename SAMS/AM tenant codes to NextGen / AL ABBAS across all tables."""
    remapped = []
    dimension_model = (using_apps.get_model("accounts", "Dimension") if using_apps else Dimension)
    user_model = (using_apps.get_model("accounts", "User") if using_apps else User)
    organisation_model = (
        using_apps.get_model("accounts", "Organisation") if using_apps else Organisation
    )
    with transaction.atomic():
        for old_code, target in LEGACY_TENANT_MAP.items():
            new_code = target["code"]
            old_dimension = dimension_model.objects.filter(code=old_code).first()
            new_dimension = dimension_model.objects.filter(code=new_code).first()

            if old_dimension and not new_dimension:
                old_dimension.code = new_code
                old_dimension.name = target["name"]
                old_dimension.sku_code = target["sku_code"]
                old_dimension.save(update_fields=["code", "name", "sku_code", "updated_at"])
                remapped.append((old_code, new_code))
            elif old_dimension and new_dimension:
                remapped.append((old_code, new_code))

            if not remapped or remapped[-1][0] != old_code:
                if user_model.objects.filter(tenant_id=old_code).exists():
                    remapped.append((old_code, new_code))
                else:
                    continue

            for model in _tenant_models(using_apps):
                if not _table_exists(model):
                    continue
                model.objects.filter(tenant_id=old_code).update(tenant_id=new_code)

            if old_dimension and new_dimension and old_dimension.pk != new_dimension.pk:
                old_dimension.is_active = False
                old_dimension.save(update_fields=["is_active", "updated_at"])

        organisation = ensure_organisation(using_apps)
        for item in DEFAULT_DIMENSIONS:
            dimension, created = dimension_model.objects.get_or_create(
                code=item["code"],
                defaults={
                    "name": item["name"],
                    "sku_code": item["sku_code"],
                    "is_active": True,
                    "organisation": organisation,
                },
            )
            updates = []
            if dimension.name != item["name"]:
                dimension.name = item["name"]
                updates.append("name")
            if dimension.sku_code != item["sku_code"]:
                dimension.sku_code = item["sku_code"]
                updates.append("sku_code")
            if getattr(dimension, "organisation_id", None) != organisation.id:
                dimension.organisation = organisation
                updates.append("organisation")
            if not dimension.is_active:
                dimension.is_active = True
                updates.append("is_active")
            if updates:
                updates.append("updated_at")
                dimension.save(update_fields=updates)

        from accounts.roles import ROLE_EMPLOYEE, ROLE_LABELS, ROLE_SUPER_ADMIN

        user_fields = {field.name for field in user_model._meta.fields}
        for user in user_model.objects.all():
            if "company_role" in user_fields and not (user.company_role or "").strip():
                role = ROLE_EMPLOYEE if user.parent_user_id else ROLE_SUPER_ADMIN
                user.company_role = role
                user.tenant_role = ROLE_LABELS[role]
                user.save(update_fields=["company_role", "tenant_role"])
            if (
                "home_division" in user_fields
                and user.tenant_id
                and not user.home_division_id
            ):
                home = dimension_model.objects.filter(code=user.tenant_id).first()
                if home:
                    user.home_division = home
                    user.save(update_fields=["home_division"])

    return remapped
