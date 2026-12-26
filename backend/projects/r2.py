import mimetypes
import uuid
from pathlib import Path

from django.conf import settings
from rest_framework.exceptions import ValidationError

ALLOWED_IMAGE_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}
MAX_PHOTO_BYTES = 8 * 1024 * 1024


def r2_configured():
    return all(
        [
            (getattr(settings, "R2_ACCOUNT_ID", "") or "").strip(),
            (getattr(settings, "R2_ACCESS_KEY_ID", "") or "").strip(),
            (getattr(settings, "R2_SECRET_ACCESS_KEY", "") or "").strip(),
            (getattr(settings, "R2_BUCKET_NAME", "") or "").strip(),
            (getattr(settings, "R2_PUBLIC_URL", "") or "").strip(),
        ]
    )


def _content_type(uploaded_file):
    content_type = (getattr(uploaded_file, "content_type", "") or "").split(";")[0].strip().lower()
    if content_type in ALLOWED_IMAGE_TYPES:
        return content_type
    guessed, _ = mimetypes.guess_type(getattr(uploaded_file, "name", "") or "")
    guessed = (guessed or "").lower()
    if guessed in ALLOWED_IMAGE_TYPES:
        return guessed
    raise ValidationError({"file": "Upload a JPG, PNG, or WEBP image."})


def validate_photo_file(uploaded_file):
    if not uploaded_file:
        raise ValidationError({"file": "Choose a photo to upload."})
    size = getattr(uploaded_file, "size", 0) or 0
    if size <= 0:
        raise ValidationError({"file": "The photo file is empty."})
    if size > MAX_PHOTO_BYTES:
        raise ValidationError({"file": "Photos must be 8 MB or smaller."})
    return _content_type(uploaded_file)


def _client():
    import boto3
    from botocore.config import Config

    endpoint = (getattr(settings, "R2_ENDPOINT", "") or "").strip()
    if not endpoint:
        endpoint = f"https://{settings.R2_ACCOUNT_ID}.r2.cloudflarestorage.com"
    return boto3.client(
        "s3",
        endpoint_url=endpoint,
        aws_access_key_id=settings.R2_ACCESS_KEY_ID,
        aws_secret_access_key=settings.R2_SECRET_ACCESS_KEY,
        region_name="auto",
        config=Config(signature_version="s3v4"),
    )


def upload_project_photo(uploaded_file, tenant_id, project_id):
    content_type = validate_photo_file(uploaded_file)
    if not r2_configured():
        raise ValidationError(
            "Cloudflare R2 is not configured. Set the R2 bucket settings before uploading photos."
        )
    extension = ALLOWED_IMAGE_TYPES[content_type]
    original_suffix = Path(getattr(uploaded_file, "name", "") or "").suffix.lower()
    if original_suffix in {".jpg", ".jpeg", ".png", ".webp"}:
        extension = ".jpg" if original_suffix == ".jpeg" else original_suffix
    key = f"projects/{tenant_id}/{project_id}/{uuid.uuid4().hex}{extension}"
    uploaded_file.seek(0)
    _client().upload_fileobj(
        uploaded_file,
        settings.R2_BUCKET_NAME,
        key,
        ExtraArgs={"ContentType": content_type},
    )
    public_url = settings.R2_PUBLIC_URL.rstrip("/")
    return f"{public_url}/{key}"
