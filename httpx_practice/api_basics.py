import uuid

import httpx
from pydantic import BaseModel, Field, SecretStr, ValidationError, field_validator


DEFAULT_URL = "https://postman-echo.com"
TIMEOUT = 5.0


class GatewayConfig(BaseModel):
    base_url: str = DEFAULT_URL
    timeout: float = TIMEOUT
    api_key: SecretStr


class PaymentPayload(BaseModel):
    amount: float = Field(gt=0)
    currency: str = Field(default="PLN", min_length=3, max_length=3)

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        if isinstance(value, str):
            return value.strip().upper()
        return value


class GatewayResponse(BaseModel):
    url: str
    data: PaymentPayload


def check_health(config: GatewayConfig) -> int:
    response = httpx.get(url=f"{config.base_url}/get", timeout=config.timeout)
    return response.status_code


def send_payment(
    config: GatewayConfig,
    amount: float,
    currency: str = "PLN",
    idempotency_key: str | None = None,
) -> GatewayResponse | None:
    key = idempotency_key or str(uuid.uuid4())
    headers = {
        "X-API-Key": config.api_key.get_secret_value(),
        "Idempotency-Key": key,
    }
    try:
        payload = PaymentPayload(amount=amount, currency=currency)
        response = httpx.post(
            url=f"{config.base_url}/post",
            headers=headers,
            json=payload.model_dump(),
            timeout=config.timeout,
        )
        response.raise_for_status()
        return GatewayResponse.model_validate(response.json())
    except ValidationError as err:
        print(f"Validation error: {err}")
        return None
    except httpx.HTTPStatusError as err:
        print(f"Error: {err.response.status_code}")
        return None
    except httpx.RequestError as err:
        print(f"Error: {err}")
        return None


if __name__ == "__main__":
    config = GatewayConfig(api_key="test_key_123")
    print(check_health(config=config))
    print(send_payment(config=config, amount=150.0))
    print(send_payment(config=config, amount=200.0, currency=" eur "))
    print(send_payment(config=config, amount=-10.0))