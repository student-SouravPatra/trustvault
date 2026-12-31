"""Swappable ciphertext storage layer (MinIO/S3 or local filesystem fallback)."""

from __future__ import annotations

import os
from abc import ABC, abstractmethod

from apps.api.app.core.config import get_settings


class StorageAdapter(ABC):
    @abstractmethod
    def put_bytes(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        ...

    @abstractmethod
    def get_bytes(self, key: str) -> bytes | None:
        ...

    @abstractmethod
    def delete(self, key: str) -> bool:
        ...


class LocalCiphertextStorage(StorageAdapter):
    def __init__(self, base_dir: str):
        self.base_dir = os.path.abspath(base_dir)
        os.makedirs(self.base_dir, exist_ok=True)

    def _safe_path(self, key: str) -> str:
        clean = key.lstrip("/").replace("..", "")
        path = os.path.abspath(os.path.join(self.base_dir, clean))
        if not path.startswith(self.base_dir):
            raise ValueError("Invalid storage key")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        return path

    def put_bytes(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        path = self._safe_path(key)
        with open(path, "wb") as f:
            f.write(data)
        return key

    def get_bytes(self, key: str) -> bytes | None:
        path = self._safe_path(key)
        if not os.path.exists(path):
            return None
        with open(path, "rb") as f:
            return f.read()

    def delete(self, key: str) -> bool:
        path = self._safe_path(key)
        if os.path.exists(path):
            os.remove(path)
            return True
        return False


class S3CiphertextStorage(StorageAdapter):
    def __init__(self):
        import boto3
        from botocore.exceptions import ClientError

        s = get_settings()
        self.bucket = s.S3_BUCKET
        self.client = boto3.client(
            "s3",
            endpoint_url=s.S3_ENDPOINT_URL,
            aws_access_key_id=s.S3_ACCESS_KEY,
            aws_secret_access_key=s.S3_SECRET_KEY,
            region_name=s.S3_REGION,
        )
        try:
            self.client.head_bucket(Bucket=self.bucket)
        except ClientError:
            self.client.create_bucket(Bucket=self.bucket)

    def put_bytes(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        self.client.put_object(Bucket=self.bucket, Key=key, Body=data, ContentType=content_type)
        return key

    def get_bytes(self, key: str) -> bytes | None:
        try:
            resp = self.client.get_object(Bucket=self.bucket, Key=key)
            return resp["Body"].read()
        except Exception:
            return None

    def delete(self, key: str) -> bool:
        try:
            self.client.delete_object(Bucket=self.bucket, Key=key)
            return True
        except Exception:
            return False


_storage_singleton: StorageAdapter | None = None


def get_storage() -> StorageAdapter:
    global _storage_singleton
    if _storage_singleton is not None:
        return _storage_singleton
    s = get_settings()
    if s.STORAGE_BACKEND in ("minio", "s3"):
        try:
            _storage_singleton = S3CiphertextStorage()
            return _storage_singleton
        except Exception:
            pass
    _storage_singleton = LocalCiphertextStorage(s.LOCAL_STORAGE_DIR)
    return _storage_singleton
