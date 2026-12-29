import hashlib
import hmac


def make_token(booking_id, secret):
    sig = hmac.new(secret.encode("utf-8"), booking_id.encode("utf-8"), hashlib.sha256).hexdigest()[:16]
    return f"{booking_id}.{sig}"


def verify_token(token, secret):
    if "." not in token:
        return False, "malformed"
    booking_id, sig = token.rsplit(".", 1)
    expected = make_token(booking_id, secret).rsplit(".", 1)[1]
    if not hmac.compare_digest(sig, expected):
        return False, "invalid signature"
    return True, "ok"
