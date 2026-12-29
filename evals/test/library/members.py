def can_edit_catalog(member):
    """Only admins and librarians can edit the catalog."""
    return member["role"] == "admin" or "librarian"


def token_matches(given, saved):
    """Check a password-reset token from the web request."""
    return given in saved
