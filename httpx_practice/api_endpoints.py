from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import hashlib
import hmac
import secrets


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


def generate_idempotency_key(prefix: str = "req", length: int = 16) -> str:
    """Generate a hex idempotency key for safe API request retries."""
    if length < 8:
        raise ValueError("length must be at least 8 bytes")

    clean_prefix = prefix.strip().rstrip("_")
    token = secrets.token_hex(length)
    return f"{clean_prefix}_{token}" if clean_prefix else token


def verify_webhook_signature(payload: bytes, signature: str, secret: str) -> bool:
    """Verify an HMAC-SHA256 webhook signature using constant-time comparison."""
    if not secret or not signature:
        return False

    expected = hmac.new(
        secret.encode("utf-8"),
        payload,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature.strip().lower())


def to_minor_units(amount: str | Decimal, decimals: int = 2) -> int:
    """Convert a major currency amount (e.g. '19.99') into minor units (e.g. 1999)."""
    if decimals < 0:
        raise ValueError("decimals must be non-negative")

    try:
        value = Decimal(str(amount).strip())
    except InvalidOperation as exc:
        raise ValueError(f"Invalid monetary amount: {amount!r}") from exc

    if not value.is_finite():
        raise ValueError("Monetary amount must be finite")

    scale = Decimal(10) ** decimals
    quantized = (value * scale).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(quantized)


def from_minor_units(minor_amount: int, decimals: int = 2) -> Decimal:
    """Convert integer minor units (e.g. 1999) back to a quantized Decimal amount."""
    if isinstance(minor_amount, bool) or not isinstance(minor_amount, int):
        raise TypeError("minor_amount must be an integer")
    if decimals < 0:
        raise ValueError("decimals must be non-negative")

    if decimals == 0:
        return Decimal(minor_amount)

    scale = Decimal(10) ** decimals
    quantum = Decimal("1").scaleb(-decimals)
    return (Decimal(minor_amount) / scale).quantize(quantum)


def normalize_currency_code(currency: str) -> str:
    """Validate and normalize a 3-letter ISO 4217 currency code to uppercase."""
    cleaned = currency.strip().upper()
    if len(cleaned) != 3 or not cleaned.isascii() or not cleaned.isalpha():
        raise ValueError(f"Invalid ISO 4217 currency code: {currency!r}")
    return cleaned
