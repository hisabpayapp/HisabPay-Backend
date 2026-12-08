from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.security import decode_access_token
from app.core.config import settings
from app.core.firebase import get_firestore_client
from app.services.data_store import db

security = HTTPBearer(auto_error=False)

def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)) -> dict:
    """Verify Firebase ID tokens; allow legacy JWT only in non-production environments."""
    if credentials is None:
        raise HTTPException(status_code=401, detail="Firebase authentication required.",
                            headers={"WWW-Authenticate": "Bearer"})
    token = credentials.credentials
    client = get_firestore_client()
    claims = None

    if client is not None:
        try:
            from firebase_admin import auth as firebase_auth
            claims = firebase_auth.verify_id_token(token, check_revoked=True)
        except Exception:
            claims = None

    if claims:
        uid = claims.get("uid") or claims.get("sub")
        if not uid:
            raise HTTPException(status_code=401, detail="Firebase token has no user identity.")
        user = db.get_user_by_id(uid)
        if not user:
            now_user = {
                "uid": uid,
                "email": (claims.get("email") or "").lower(),
                "name": claims.get("name") or claims.get("email", "").split("@")[0] or "HisabPay User",
                "phone": claims.get("phone_number"),
            }
            user = db.create_user(now_user)
        return user

    if settings.ENVIRONMENT.lower() not in {"production", "prod"}:
        payload = decode_access_token(token)
        if payload:
            uid = payload.get("sub") or payload.get("uid")
            user = db.get_user_by_id(uid) if uid else None
            if user:
                return user

    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Invalid, expired, or revoked Firebase ID token.",
                        headers={"WWW-Authenticate": "Bearer"})
