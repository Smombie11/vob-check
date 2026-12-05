import base64
import hashlib
import hmac
import json
import os
import time

from fastapi import Header, HTTPException, Request


JWT_SECRET = os.getenv("JWT_SECRET", "change-this-jwt-secret-in-production")


def encode_user_token(user_id: str, expires_in: int = 60 * 60 * 24 * 30) -> str:
    """Erzeugt ein signiertes HMAC-JWT ohne externe Abhängigkeiten."""
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {"sub": user_id, "exp": int(time.time()) + expires_in}

    def encode_part(data: dict) -> str:
        raw = json.dumps(data, separators=(",", ":")).encode("utf-8")
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")

    unsigned = f"{encode_part(header)}.{encode_part(payload)}"
    signature = hmac.new(JWT_SECRET.encode("utf-8"), unsigned.encode("ascii"), hashlib.sha256).digest()
    encoded_signature = base64.urlsafe_b64encode(signature).rstrip(b"=").decode("ascii")
    return f"{unsigned}.{encoded_signature}"


def decode_user_token(token: str) -> str:
    """Validiert ein HMAC-JWT und liefert die user_id."""
    try:
        header_part, payload_part, signature_part = token.split(".")
        unsigned = f"{header_part}.{payload_part}"
        expected = hmac.new(JWT_SECRET.encode("utf-8"), unsigned.encode("ascii"), hashlib.sha256).digest()
        supplied = base64.urlsafe_b64decode(signature_part + "=" * (-len(signature_part) % 4))
        if not hmac.compare_digest(expected, supplied):
            raise ValueError

        payload_raw = base64.urlsafe_b64decode(payload_part + "=" * (-len(payload_part) % 4))
        payload = json.loads(payload_raw)
        if int(payload["exp"]) < int(time.time()) or not payload.get("sub"):
            raise ValueError
        return str(payload["sub"])
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Ungueltiges oder abgelaufenes Token") from exc


def get_current_user_id(
    request: Request,
    authorization: str | None = Header(default=None),
    x_user_id: str | None = Header(default=None, alias="X-User-ID"),
) -> str:
    """Liefert die user_id aus JWT, Übergangsheader oder dem lokalen Default-Bereich."""
    if authorization:
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() == "bearer" and token:
            return decode_user_token(token)

    if x_user_id and x_user_id.strip():
        return x_user_id.strip()

    return "default"
