import time
import uuid

import httpx
from pydantic import BaseModel, Field, SecretStr, ValidationError, field_validator


DEFAULT_URL = "https://postman-echo.com"
TIMEOUT = 5.0


class GatewayConfig(BaseModel):
    base_url: str = DEFAULT_URL
    timeout: float = TIMEOUT
    api_key: SecretStr
    max_retries: int = Field(default=3, ge=1)
    retry_delay: float = Field(default=0.5, ge=0)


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

    def check_health(self) -> int:
        response = self._client.get("/get")
        return response.status_code

    def send_payment(
        self,
        amount: float,
        currency: str = "PLN",
        idempotency_key: str | None = None,
    ) -> GatewayResponse | None:
        key = idempotency_key or str(uuid.uuid4())
        try:
            payload = PaymentPayload(amount=amount, currency=currency)
        except ValidationError as err:
            print(f"Validation error: {err}")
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
                print(f"Response validation error: {err}")
                return None
            except httpx.HTTPStatusError as err:
                status = err.response.status_code
                if status < 500 and status != 429:
                    print(f"Non-retryable HTTP error: {status}")
                    return None
                print(f"HTTP {status}, attempt {attempt}/{self.config.max_retries}")
            except httpx.RequestError as err:
                print(f"Network error, attempt {attempt}/{self.config.max_retries}: {err}")

            if attempt < self.config.max_retries:
                time.sleep(self.config.retry_delay * (2 ** (attempt - 1)))

        return None


if __name__ == "__main__":
    config = GatewayConfig(api_key="test_key_123")
    with PaymentGatewayClient(config=config) as gateway:
        print(gateway.check_health())
        print(gateway.send_payment(amount=150.0))
        print(gateway.send_payment(amount=200.0, currency=" eur "))
        print(gateway.send_payment(amount=-10.0))