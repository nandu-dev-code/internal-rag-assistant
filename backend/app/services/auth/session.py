import json
import secrets
from typing import Optional, Dict
from datetime import datetime, timezone, timedelta
from app.core.config import settings

# In-memory session store (can be replaced by Redis in enterprise cluster environments)
# maps session_token -> {"user_id": str, "active_role": Optional[str], "expires_at": datetime}
_SESSION_STORE: Dict[str, Dict] = {}

def create_session(user_id: str, active_role: Optional[str] = None) -> str:
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=settings.SESSION_MAX_AGE_SECONDS)
    _SESSION_STORE[token] = {
        "user_id": user_id,
        "active_role": active_role,
        "expires_at": expires_at
    }
    return token

def get_session_data(token: str) -> Optional[Dict]:
    session = _SESSION_STORE.get(token)
    if not session:
        return None
    if datetime.now(timezone.utc) > session["expires_at"]:
        del _SESSION_STORE[token]
        return None
    return session

def get_session_user_id(token: str) -> Optional[str]:
    session = get_session_data(token)
    return session["user_id"] if session else None

def revoke_session(token: str):
    if token in _SESSION_STORE:
        del _SESSION_STORE[token]
