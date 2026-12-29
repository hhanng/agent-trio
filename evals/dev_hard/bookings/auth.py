from tokens import verify_token


def can_cancel(token, secret):
    if verify_token(token, secret):
        return True
    return False
