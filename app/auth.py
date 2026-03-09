import os
import hashlib
import hmac
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

# --- Configuration -----------------------------------------------------------

ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
# Plain-text password kept in env; hashed at comparison time so the raw value
# never travels further than this module.
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "TechShop2026!")
SECRET_KEY = os.environ.get("SECRET_KEY", "change-me-in-production-please")

_serializer = URLSafeTimedSerializer(SECRET_KEY)
SESSION_COOKIE = "session_token"
SESSION_MAX_AGE = 60 * 60 * 8  # 8 hours


# --- Helpers ------------------------------------------------------------------

def _hash_password(password: str) -> str:
    """Simple SHA-256 hash (sufficient for a single-admin app)."""
    return hashlib.sha256(password.encode()).hexdigest()


def verify_credentials(username: str, password: str) -> bool:
    """Return True if credentials match the configured admin account."""
    if username != ADMIN_USER:
        return False
    return hmac.compare_digest(
        _hash_password(password),
        _hash_password(ADMIN_PASSWORD),
    )


def create_session_token() -> str:
    """Create a signed token that proves the user is authenticated."""
    return _serializer.dumps({"user": ADMIN_USER})


def validate_session_token(token: str) -> bool:
    """Return True if the token is valid and not expired."""
    try:
        _serializer.loads(token, max_age=SESSION_MAX_AGE)
        return True
    except (BadSignature, SignatureExpired):
        return False


def hash_ip(ip: str) -> str:
    """One-way hash of visitor IP for privacy-friendly analytics."""
    return hashlib.sha256(ip.encode()).hexdigest()[:16]
