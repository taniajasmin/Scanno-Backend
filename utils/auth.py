import os
import time
import hashlib
import hmac
import base64
import secrets

_EPHEMERAL_DEV_SECRET = secrets.token_hex(32)
TOKEN_TTL_SECONDS = int(os.getenv("TOKEN_TTL_SECONDS", "86400"))


def _get_secret_key() -> str:
    return os.getenv("SCANNO_SECRET_KEY") or _EPHEMERAL_DEV_SECRET


def generate_token(username: str) -> str:
    timestamp = str(int(time.time()))
    raw = f"{username}:{timestamp}".encode()
    sig = hmac.new(_get_secret_key().encode(), raw, hashlib.sha256).hexdigest()
    return base64.urlsafe_b64encode(f"{username}:{timestamp}:{sig}".encode()).decode()


def verify_token(token: str) -> bool:
    try:
        decoded = base64.urlsafe_b64decode(token.encode()).decode()
        username, timestamp, sig = decoded.split(":")
        issued_at = int(timestamp)
        if time.time() - issued_at > TOKEN_TTL_SECONDS:
            return False
        raw = f"{username}:{timestamp}".encode()
        valid_sig = hmac.new(_get_secret_key().encode(), raw, hashlib.sha256).hexdigest()
        return hmac.compare_digest(valid_sig, sig)
    except Exception:
        return False
