"""Pure service-credential verification, separate from browser sessions."""
import hashlib
import hmac


def verify_service_credential(con, supplied, now, environ):
    if not isinstance(supplied, str) or len(supplied) > 4096 or not supplied.startswith('Bearer '):
        return False
    token = supplied[7:]
    if not token:
        return False
    row = con.execute('SELECT digest,expires FROM ai_service_credentials WHERE id=1').fetchone()
    if row is not None:
        # A rotated or revoked credential must never fall back to the environment token.
        digest, expiry = row
        return (isinstance(digest, str) and len(digest) == 64 and digest.isascii()
                and type(expiry) is int and expiry > now
                and hmac.compare_digest(hashlib.sha256(token.encode()).hexdigest(), digest))
    secret = environ.get('VISION_AI_SERVICE_TOKEN', '')
    expiry = environ.get('VISION_AI_SERVICE_EXPIRY', '')
    if expiry:
        try:
            if int(expiry) <= now:
                return False
        except (TypeError, ValueError):
            return False
    return isinstance(secret, str) and len(secret) >= 32 and hmac.compare_digest(token.encode(), secret.encode())
