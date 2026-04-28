import hashlib
import hmac


def build_hmac_signature(payload: bytes, secret: str) -> str:
    return hmac.new(
        key=secret.encode("utf-8"),
        msg=payload,
        digestmod=hashlib.sha256,
    ).hexdigest()


def verify_hmac_signature(
    payload: bytes,
    signature: str,
    secret: str,
) -> bool:
    expected = build_hmac_signature(payload, secret)
    return hmac.compare_digest(expected, signature)
