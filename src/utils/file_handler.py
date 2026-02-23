"""
File Handler
Abstraction over local storage and AWS S3 for resume storage.
"""

import os
import uuid
from pathlib import Path
from typing import BinaryIO

import boto3
from botocore.exceptions import ClientError

from src.config import get_settings
from src.utils.logging import get_logger

logger = get_logger(__name__)


class FileHandler:
    """Handles file storage — local disk or S3 depending on config."""

    def __init__(self):
        self.settings = get_settings()
        self._s3_client = None

        if self.settings.use_s3:
            self._s3_client = boto3.client(
                "s3",
                aws_access_key_id=self.settings.aws_access_key_id,
                aws_secret_access_key=self.settings.aws_secret_access_key,
                region_name=self.settings.s3_region,
            )
        else:
            # Create local storage directory if it doesn't exist
            Path(self.settings.storage_dir).mkdir(parents=True, exist_ok=True)

    def save_file(self, file: BinaryIO, filename: str, job_id: str) -> str:
        """
        Save an uploaded file. Returns the storage path/key.

        Args:
            file: File-like object to save
            filename: Original filename
            job_id: Job ID for organizing files

        Returns:
            Storage path (S3 key or local path)
        """
        # Generate unique filename to avoid collisions
        ext = Path(filename).suffix
        unique_name = f"{uuid.uuid4().hex}{ext}"
        storage_key = f"{job_id}/{unique_name}"

        if self.settings.use_s3:
            return self._save_to_s3(file, storage_key)
        else:
            return self._save_to_local(file, storage_key)

    def _save_to_s3(self, file: BinaryIO, key: str) -> str:
        """Upload file to S3."""
        try:
            self._s3_client.upload_fileobj(
                file,
                self.settings.s3_bucket_name,
                key,
                ExtraArgs={"ContentType": "application/octet-stream"},
            )
            logger.info("file_uploaded_s3", bucket=self.settings.s3_bucket_name, key=key)
            return f"s3://{self.settings.s3_bucket_name}/{key}"
        except ClientError as e:
            logger.error("s3_upload_failed", key=key, error=str(e))
            raise

    def _save_to_local(self, file: BinaryIO, key: str) -> str:
        """Save file to local storage."""
        local_path = Path(self.settings.storage_dir) / key
        local_path.parent.mkdir(parents=True, exist_ok=True)

        with open(local_path, "wb") as f:
            content = file.read()
            f.write(content)

        logger.info("file_saved_local", path=str(local_path))
        return str(local_path)

    def get_file_path(self, storage_path: str) -> str:
        """
        Get a local file path for processing.
        If S3, downloads to temp; if local, returns as-is.
        """
        if storage_path.startswith("s3://"):
            return self._download_from_s3(storage_path)
        return storage_path

    def _download_from_s3(self, s3_path: str) -> str:
        """Download file from S3 to temporary local path."""
        # Parse s3://bucket/key
        parts = s3_path.replace("s3://", "").split("/", 1)
        bucket = parts[0]
        key = parts[1]

        local_path = Path(self.settings.storage_dir) / "tmp" / key
        local_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            self._s3_client.download_file(bucket, key, str(local_path))
            logger.info("file_downloaded_s3", s3_path=s3_path, local_path=str(local_path))
            return str(local_path)
        except ClientError as e:
            logger.error("s3_download_failed", s3_path=s3_path, error=str(e))
            raise

    def delete_file(self, storage_path: str) -> None:
        """Delete a file from storage."""
        if storage_path.startswith("s3://"):
            parts = storage_path.replace("s3://", "").split("/", 1)
            try:
                self._s3_client.delete_object(Bucket=parts[0], Key=parts[1])
                logger.info("file_deleted_s3", path=storage_path)
            except ClientError as e:
                logger.error("s3_delete_failed", path=storage_path, error=str(e))
        else:
            try:
                os.remove(storage_path)
                logger.info("file_deleted_local", path=storage_path)
            except OSError as e:
                logger.error("local_delete_failed", path=storage_path, error=str(e))
