import os
import uuid
import aiofiles
from fastapi import UploadFile, HTTPException
from app.core.config import settings

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}
ALLOWED_ZIP_TYPES = {"application/zip", "application/x-zip-compressed"}


def _unique_filename(original: str) -> str:
    ext = os.path.splitext(original)[-1].lower()
    return f"{uuid.uuid4().hex}{ext}"


async def save_file(upload: UploadFile, subfolder: str, allowed_types: set) -> str:
    """
    Save an uploaded file and return a URL/path string.

    Backends (set STORAGE_BACKEND in .env):
      - "local"      : saves to LOCAL_UPLOAD_DIR on disk (dev only)
      - "cloudinary" : free tier, works on Vercel/Render (recommended for prod)
      - "s3"         : AWS S3 (paid, full control)
    """
    if upload.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {upload.content_type}. Allowed: {allowed_types}",
        )

    filename = _unique_filename(upload.filename)

    if settings.STORAGE_BACKEND == "s3":
        return await _save_to_s3(upload, subfolder, filename)
    if settings.STORAGE_BACKEND == "cloudinary":
        return await _save_to_cloudinary(upload, subfolder)
    return await _save_to_local(upload, subfolder, filename)


# ── Local (dev only) ──────────────────────────────────────────────────────────

async def _save_to_local(upload: UploadFile, subfolder: str, filename: str) -> str:
    directory = os.path.join(settings.LOCAL_UPLOAD_DIR, subfolder)
    os.makedirs(directory, exist_ok=True)
    file_path = os.path.join(directory, filename)

    async with aiofiles.open(file_path, "wb") as f:
        content = await upload.read()
        await f.write(content)

    return f"/static/{subfolder}/{filename}"


# ── Cloudinary (free tier, Vercel-compatible) ─────────────────────────────────
# Free plan: 25 GB storage, 25 GB bandwidth/month — plenty for an LMS MVP.
# Setup: https://cloudinary.com → sign up free → Dashboard → copy credentials.
# Install: pip install cloudinary

async def _save_to_cloudinary(upload: UploadFile, subfolder: str) -> str:
    try:
        import cloudinary
        import cloudinary.uploader
    except ImportError:
        raise HTTPException(
            status_code=500,
            detail="Cloudinary package not installed. Run: pip install cloudinary",
        )

    cloudinary.config(
        cloud_name=settings.CLOUDINARY_CLOUD_NAME,
        api_key=settings.CLOUDINARY_API_KEY,
        api_secret=settings.CLOUDINARY_API_SECRET,
        secure=True,
    )

    content = await upload.read()
    result = cloudinary.uploader.upload(
        content,
        folder=f"lms/{subfolder}",
        resource_type="auto",   # handles both images and zip files
    )
    return result["secure_url"]


# ── AWS S3 ────────────────────────────────────────────────────────────────────

async def _save_to_s3(upload: UploadFile, subfolder: str, filename: str) -> str:
    import boto3
    from botocore.exceptions import BotoCoreError, ClientError

    s3_key = f"{subfolder}/{filename}"
    try:
        s3 = boto3.client(
            "s3",
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION,
        )
        content = await upload.read()
        s3.put_object(
            Bucket=settings.AWS_BUCKET_NAME,
            Key=s3_key,
            Body=content,
            ContentType=upload.content_type,
        )
    except (BotoCoreError, ClientError) as e:
        raise HTTPException(status_code=500, detail=f"S3 upload failed: {str(e)}")

    return f"https://{settings.AWS_BUCKET_NAME}.s3.{settings.AWS_REGION}.amazonaws.com/{s3_key}"