import os
import logging
from typing import Optional
from app.core.config import settings

logger = logging.getLogger(__name__)
_firebase_initialized = False
_firestore_client = None

def init_firebase():
    """Initialize Firebase Admin using a service account or application default credentials."""
    global _firebase_initialized, _firestore_client
    if _firebase_initialized:
        return _firestore_client

    try:
        import firebase_admin
        from firebase_admin import credentials, firestore

        if not firebase_admin._apps:
            cred_path = settings.FIREBASE_CREDENTIALS_PATH
            if cred_path:
                if not os.path.isfile(cred_path):
                    raise FileNotFoundError("FIREBASE_CREDENTIALS_PATH does not exist.")
                cred = credentials.Certificate(cred_path)
                firebase_admin.initialize_app(cred, {
                    "projectId": settings.FIREBASE_PROJECT_ID,
                    "storageBucket": settings.FIREBASE_STORAGE_BUCKET,
                })
            elif settings.ENVIRONMENT.lower() in {"production", "prod"}:
                # Cloud Run/App Hosting can use Application Default Credentials.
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
