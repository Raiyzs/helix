import hashlib
import secrets
import os
import base64
from cryptography.fernet import Fernet


def _get_fernet() -> Fernet:
    key = os.environ.get("ENCRYPTION_KEY", "")
    if not key:
        # derive from SECRET_KEY — deterministic but not ideal for production
        raw = os.environ.get("SECRET_KEY", "helix-dev-key").encode()
        derived = hashlib.sha256(raw).digest()
        key = base64.urlsafe_b64encode(derived).decode()
    return Fernet(key.encode())


def encrypt(plaintext: str) -> str:
    f = _get_fernet()
    return f.encrypt(plaintext.encode()).decode()


def decrypt(ciphertext: str) -> str:
    f = _get_fernet()
    return f.decrypt(ciphertext.encode()).decode()


def hash_key(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def generate_api_key() -> tuple[str, str, str]:
    """Returns (full_key, prefix_shown, hash)."""
    token = secrets.token_urlsafe(32)
    full_key = f"hx-sk-{token}"
    prefix = f"hx-sk-{token[:8]}"
    key_hash = hash_key(full_key)
    return full_key, prefix, key_hash
