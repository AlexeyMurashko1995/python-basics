import hashlib
import hmac
import time
import uuid
from typing import Literal

import httpx
from pydantic import BaseModel, Field, SecretStr, ValidationError, field_validator


URL = "https://postman-echo.com"
TIMEOUT = 5.0


class GatewayConfig(BaseModel):
    base_url: str = URL
    timeout: float = TIMEOUT
    api_key: SecretStr
    webhook_secret: SecretStr = Field(default=SecretStr("whsec_test_secret"))
    max_retries: int = Field(default=3, ge=1)
    retry_delay: float = Field(default=0.5, ge=0)


class PaymentPayload(BaseModel):
    amount: float = Field(gt=0)
    currency: str = Field(min_length=3, max_length=3)

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        if isinstance(value, str):
            return value.strip().upper()
        return value


class GatewayResponse(BaseModel):
    url: str
    data: PaymentPayload


class WebhookEvent(BaseModel):
    event_id: str
    event_type: Literal["payment.succeeded", "payment.failed", "payment.refunded"]
    amount: float = Field(gt=0)
    currency: str = Field(min_length=3, max_length=3)


def get_request() -> int:
    response = httpx.get(url=f"{URL}/get", timeout=TIMEOUT)
    return response.status_code


def get_json(query: str) -> dict:
    params = {"q": query}
    response = httpx.get(url=f"{URL}/get", timeout=TIMEOUT, params=params)
    return response.json()


def post_request(message: str, amount: float) -> dict:
    payload = {"message": message, "amount": amount}
    response = httpx.post(url=f"{URL}/post", timeout=TIMEOUT, json=payload)
    return response.json()


def get_json_headers(api_key: str) -> dict:
    headers = {"X-API-Key": api_key}
    response = httpx.get(url=f"{URL}/get", timeout=TIMEOUT, headers=headers)
    return response.json()


def check_status(status: int) -> bool:
    try:
        response = httpx.get(url=f"{URL}/status/{status}", timeout=TIMEOUT)
        response.raise_for_status()
        return True
    except httpx.HTTPStatusError as err:
        print(f"Error: {err}")
        return False
    except httpx.RequestError as err:
        print(f"Error: {err}")
        return False


def get_session(api_key: str) -> dict:
    with httpx.Client(base_url=URL, timeout=TIMEOUT, headers={"X-API-Key": api_key}) as client:
        response = client.get("/get")
        response.raise_for_status()
        return response.json()


def post_session(api_key: str, amount: float, currency: str) -> dict:
    payload = {"amount": amount, "currency": currency}
    with httpx.Client(base_url=URL, timeout=TIMEOUT, headers={"X-API-Key": api_key}) as client:
        response = client.post("/post", json=payload)
        response.raise_for_status()
        return response.json()


def post_validated(api_key: str, amount: float, currency: str) -> GatewayResponse:
    raw_data = post_session(api_key=api_key, amount=amount, currency=currency)
    return GatewayResponse.model_validate(raw_data)


def safe_post_validated(api_key: str, amount: float, currency: str) -> GatewayResponse | None:
    try:
        return post_validated(api_key=api_key, amount=amount, currency=currency)
    except (httpx.HTTPError, ValidationError) as err:
        print(f"Validation or HTTP error: {err}")
        return None


def configured_get(config: GatewayConfig) -> dict:
    headers = {"X-API-Key": config.api_key.get_secret_value()}
    with httpx.Client(
        base_url=config.base_url,
        timeout=config.timeout,
        headers=headers,
    ) as client:
        response = client.get("/get")
        response.raise_for_status()
        return response.json()


def post_idempotent(
    config: GatewayConfig,
    amount: float,
    currency: str,
    idempotency_key: str | None = None,
) -> GatewayResponse:
    key = idempotency_key or str(uuid.uuid4())
    validated_payload = PaymentPayload(amount=amount, currency=currency)
    headers = {
        "X-API-Key": config.api_key.get_secret_value(),
        "Idempotency-Key": key,
    }
    with httpx.Client(
        base_url=config.base_url,
        timeout=config.timeout,
        headers=headers,
    ) as client:
        response = client.post("/post", json=validated_payload.model_dump())
        response.raise_for_status()
        return GatewayResponse.model_validate(response.json())


def safe_post_idempotent(
    config: GatewayConfig,
    amount: float,
    currency: str,
    idempotency_key: str | None = None,
) -> GatewayResponse | None:
    key = idempotency_key or str(uuid.uuid4())
    try:
        return post_idempotent(
            config=config,
            amount=amount,
            currency=currency,
            idempotency_key=key,
        )
    except ValidationError as err:
        print(f"[ValidationError] Invalid payload or response: {err}")
    except httpx.TimeoutException as err:
        print(f"[Timeout] Gateway timed out (safe retry key={key}): {err}")
    except httpx.HTTPStatusError as err:
        print(f"[HTTP {err.response.status_code}] Gateway rejected request: {err}")
    except httpx.RequestError as err:
        print(f"[NetworkError] Connection failed: {err}")
    return None


def post_with_retry(
    config: GatewayConfig,
    amount: float,
    currency: str,
    idempotency_key: str | None = None,
) -> GatewayResponse | None:
    key = idempotency_key or str(uuid.uuid4())
    for attempt in range(1, config.max_retries + 1):
        try:
            return post_idempotent(
                config=config,
                amount=amount,
                currency=currency,
                idempotency_key=key,
            )
        except ValidationError as err:
            print(f"[ValidationError] Aborting without retry: {err}")
            return None
        except httpx.HTTPStatusError as err:
            status = err.response.status_code
            if status < 500 and status != 429:
                print(f"[HTTP {status}] Non-retryable client error: {err}")
                return None
            print(f"[HTTP {status}] Attempt {attempt}/{config.max_retries} failed (key={key})")
        except (httpx.TimeoutException, httpx.RequestError) as err:
            print(f"[TransientError] Attempt {attempt}/{config.max_retries} failed (key={key}): {err}")

        if attempt < config.max_retries:
            backoff = config.retry_delay * (2 ** (attempt - 1))
            time.sleep(backoff)

    print(f"[Failed] All {config.max_retries} attempts exhausted for key={key}")
    return None


class PaymentGatewayClient:
    def __init__(self, config: GatewayConfig) -> None:
        self.config = config
        self._client = httpx.Client(
            base_url=config.base_url,
            timeout=config.timeout,
            headers={"X-API-Key": config.api_key.get_secret_value()},
        )

    def __enter__(self) -> "PaymentGatewayClient":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self._client.close()

    def send_payment(
        self,
        amount: float,
        currency: str,
        idempotency_key: str | None = None,
    ) -> GatewayResponse | None:
        key = idempotency_key or str(uuid.uuid4())
        try:
            payload = PaymentPayload(amount=amount, currency=currency)
        except ValidationError as err:
            print(f"[ValidationError] Invalid payload: {err}")
            return None

        for attempt in range(1, self.config.max_retries + 1):
            try:
                response = self._client.post(
                    "/post",
                    json=payload.model_dump(),
                    headers={"Idempotency-Key": key},
                )
                response.raise_for_status()
                return GatewayResponse.model_validate(response.json())
            except ValidationError as err:
                print(f"[ResponseValidationError] Invalid gateway response: {err}")
                return None
            except httpx.HTTPStatusError as err:
                status = err.response.status_code
                if status < 500 and status != 429:
                    print(f"[HTTP {status}] Non-retryable client error: {err}")
                    return None
                print(f"[HTTP {status}] Attempt {attempt}/{self.config.max_retries} failed (key={key})")
            except (httpx.TimeoutException, httpx.RequestError) as err:
                print(f"[TransientError] Attempt {attempt}/{self.config.max_retries} failed (key={key}): {err}")

            if attempt < self.config.max_retries:
                backoff = self.config.retry_delay * (2 ** (attempt - 1))
                time.sleep(backoff)

        print(f"[Failed] All {self.config.max_retries} attempts exhausted for key={key}")
        return None


def compute_signature(raw_body: bytes, secret: SecretStr) -> str:
    return hmac.new(
        key=secret.get_secret_value().encode("utf-8"),
        msg=raw_body,
        digestmod=hashlib.sha256,
    ).hexdigest()


def verify_and_parse_webhook(
    raw_body: bytes,
    signature: str,
    secret: SecretStr,
) -> WebhookEvent | None:
    expected = compute_signature(raw_body=raw_body, secret=secret)
    if not hmac.compare_digest(expected, signature):
        print("[SecurityError] Invalid webhook HMAC signature")
        return None
    try:
        return WebhookEvent.model_validate_json(raw_body)
    except ValidationError as err:
        print(f"[WebhookValidationError] Invalid event payload: {err}")
        return None


if __name__ == "__main__":
    config = GatewayConfig(api_key="123.123.10.1")

    with PaymentGatewayClient(config=config) as gateway:
        print(gateway.send_payment(amount=150.0, currency="PLN"))

    raw_event = b'{"event_id": "evt_101", "event_type": "payment.succeeded", "amount": 150.0, "currency": "PLN"}'
    valid_sig = compute_signature(raw_body=raw_event, secret=config.webhook_secret)

    # 1. Valid signed webhook event
    print(verify_and_parse_webhook(raw_body=raw_event, signature=valid_sig, secret=config.webhook_secret))

    # 2. Tampered webhook payload rejected by HMAC check
    tampered_event = b'{"event_id": "evt_101", "event_type": "payment.succeeded", "amount": 9999.0, "currency": "PLN"}'
    print(verify_and_parse_webhook(raw_body=tampered_event, signature=valid_sig, secret=config.webhook_secret))