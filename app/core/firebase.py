import os
import json
import base64
import logging
from typing import Optional

from app.core.config import settings

logger = logging.getLogger(__name__)

_firebase_app = None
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
    return None


def get_firebase_admin_app():
    """Return an initialized Firebase Admin app or raise a clear configuration error."""
    global _firebase_app
    if _firebase_app is not None:
        return _firebase_app

    import firebase_admin
    from firebase_admin import credentials

    # Reuse an app initialized elsewhere in this process.
    if firebase_admin._apps:
        _firebase_app = firebase_admin.get_app()
        return _firebase_app

    options = {}
    if settings.FIREBASE_PROJECT_ID:
        options["projectId"] = settings.FIREBASE_PROJECT_ID
    if settings.FIREBASE_STORAGE_BUCKET:
        options["storageBucket"] = settings.FIREBASE_STORAGE_BUCKET

    cred_json = settings.FIREBASE_CREDENTIALS_JSON
    cred_path = settings.FIREBASE_CREDENTIALS_PATH

    if cred_json:
        raw = cred_json.strip()
        if not raw.startswith("{"):
            raw = base64.b64decode(raw).decode("utf-8")
        credential = credentials.Certificate(json.loads(raw))
        _firebase_app = firebase_admin.initialize_app(credential, options or None)
    elif cred_path:
        resolved = _resolve_credentials_path(cred_path)
        if not resolved:
            raise FileNotFoundError(
                f"Firebase service-account file not found: {cred_path}. "
                "Set FIREBASE_CREDENTIALS_PATH to a valid path or configure FIREBASE_CREDENTIALS_JSON."
            )
        credential = credentials.Certificate(resolved)
        _firebase_app = firebase_admin.initialize_app(credential, options or None)
    elif settings.ENVIRONMENT.lower() in {"production", "prod"}:
        # Uses Application Default Credentials on supported hosting platforms.
        _firebase_app = firebase_admin.initialize_app(options=options or None)
    else:
        raise RuntimeError(
            "Firebase Admin credentials are not configured. Set FIREBASE_CREDENTIALS_PATH "
            "or FIREBASE_CREDENTIALS_JSON in backend/.env."
        )

    logger.info("Firebase Admin initialized for project %s", settings.FIREBASE_PROJECT_ID or "from credentials")
    return _firebase_app


def init_firebase():
    """Initialize and return Firestore. Firebase Admin auth can be initialized independently."""
    global _firestore_client
    if _firestore_client is not None:
        return _firestore_client
    try:
        from firebase_admin import firestore
        app = get_firebase_admin_app()
        _firestore_client = firestore.client(app=app)
        logger.info("Firestore initialized.")
        return _firestore_client
    except Exception:
        logger.exception("Firestore initialization failed.")
        if settings.ENVIRONMENT.lower() in {"production", "prod"}:
            raise
        return None


def get_firestore_client():
    return init_firebase()


def is_firebase_active() -> bool:
    return _firestore_client is not None
