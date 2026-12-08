import os
import json
import base64
import logging
from typing import Optional
from app.core.config import settings

logger = logging.getLogger(__name__)
_firebase_initialized = False
_firestore_client = None


def _resolve_credentials_path(cred_path: str) -> Optional[str]:
    candidates = [
        cred_path,
        os.path.join("/etc/secrets", os.path.basename(cred_path)),
        os.path.join(os.getcwd(), os.path.basename(cred_path)),
    ]
    for path in candidates:
        if path and os.path.isfile(path):
            return path
    if os.path.isdir("/etc/secrets"):
        for fname in sorted(os.listdir("/etc/secrets")):
            if fname.lower().endswith(".json"):
                return os.path.join("/etc/secrets", fname)
    return None


def init_firebase():
    """Initialize Firebase Admin using FIREBASE_CREDENTIALS_JSON, a service account file, or ADC."""
    global _firebase_initialized, _firestore_client
    if _firebase_initialized:
        return _firestore_client

    try:
        import firebase_admin
        from firebase_admin import credentials, firestore

        if not firebase_admin._apps:
            cred_json = settings.FIREBASE_CREDENTIALS_JSON
            cred_path = settings.FIREBASE_CREDENTIALS_PATH
            if cred_json:
                raw = cred_json.strip()
                if not raw.startswith("{"):
                    raw = base64.b64decode(raw).decode("utf-8")
                cred = credentials.Certificate(json.loads(raw))
                firebase_admin.initialize_app(cred, {
                    "projectId": settings.FIREBASE_PROJECT_ID,
                    "storageBucket": settings.FIREBASE_STORAGE_BUCKET,
                })
            elif cred_path:
                resolved = _resolve_credentials_path(cred_path)
                if not resolved:
                    raise FileNotFoundError(
                        f"FIREBASE_CREDENTIALS_PATH '{cred_path}' does not exist (also checked /etc/secrets/)."
                    )
                cred = credentials.Certificate(resolved)
                firebase_admin.initialize_app(cred, {
                    "projectId": settings.FIREBASE_PROJECT_ID,
                    "storageBucket": settings.FIREBASE_STORAGE_BUCKET,
                })
            elif settings.ENVIRONMENT.lower() in {"production", "prod"}:
                firebase_admin.initialize_app(options={
                    "projectId": settings.FIREBASE_PROJECT_ID,
                    "storageBucket": settings.FIREBASE_STORAGE_BUCKET,
                })
            else:
                logger.info("Firebase credentials not configured; local in-memory mode enabled.")
                return None

        _firestore_client = firestore.client()
        _firebase_initialized = True
        logger.info("Firebase Admin and Firestore initialized.")
        return _firestore_client
    except Exception:
        logger.exception("Firebase initialization failed.")
        if settings.ENVIRONMENT.lower() in {"production", "prod"}:
            raise
        return None

def get_firestore_client():
    return init_firebase()

def is_firebase_active() -> bool:
    return _firebase_initialized
