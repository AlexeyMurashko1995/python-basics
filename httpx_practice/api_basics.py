import uuid

import httpx
from pydantic import BaseModel, Field, ValidationError, field_validator


TIMEOUT = 5.0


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


def check_health(url: str) -> int:
    response = httpx.get(url=url, timeout=TIMEOUT)
    return response.status_code


def send_payment(
    url: str,
    api_key: str,
    amount: float,
    currency: str = "PLN",
    idempotency_key: str | None = None,
) -> GatewayResponse | None:
    key = idempotency_key or str(uuid.uuid4())
    headers = {
        "X-API-Key": api_key,
        "Idempotency-Key": key,
    }
    try:
        payload = PaymentPayload(amount=amount, currency=currency)
        response = httpx.post(
            url=url,
            headers=headers,
            json=payload.model_dump(),
            timeout=TIMEOUT,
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
    print(check_health(url="https://postman-echo.com/get"))
    print(send_payment(url="https://postman-echo.com/post", api_key="test_key_123", amount=150.0))
    print(send_payment(url="https://postman-echo.com/post", api_key="test_key_123", amount=200.0, currency=" eur "))
    print(send_payment(url="https://postman-echo.com/status/401", api_key="test_key_123", amount=150.0))
    print(send_payment(url="https://postman-echo.com/post", api_key="test_key_123", amount=-10.0))