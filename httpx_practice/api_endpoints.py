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