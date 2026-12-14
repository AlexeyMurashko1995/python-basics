def mask_secret(value: str, visible_chars: int = 4) -> str:
    """Mask a sensitive string (API key or token), leaving trailing characters visible."""
    if visible_chars < 0:
        raise ValueError("visible_chars must be non-negative")

    cleaned = value.strip()
    if not cleaned:
        return ""

    if len(cleaned) <= visible_chars:
        return "*" * len(cleaned)

    hidden_length = len(cleaned) - visible_chars
    return f"{'*' * hidden_length}{cleaned[-visible_chars:]}"


def mask_email(email: str) -> str:
    """Mask the local part of an email address for safe logging."""
    cleaned = email.strip()
    if "@" not in cleaned:
        return mask_secret(cleaned, visible_chars=2)

    local_part, domain = cleaned.split("@", maxsplit=1)
    if len(local_part) <= 1:
        return f"*@{domain}"

    masked_local = f"{local_part[0]}{'*' * (len(local_part) - 1)}"
    return f"{masked_local}@{domain}"