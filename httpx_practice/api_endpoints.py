def mask_secret(value: str, visible_chars: int = 4) -> str:
    """Mask a sensitive string (API key or token), leaving trailing characters visible."""
    if len(value) <= visible_chars:
        return "*" * len(value)

    hidden_length = len(value) - visible_chars
    return f"{'*' * hidden_length}{value[-visible_chars:]}"