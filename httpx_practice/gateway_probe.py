import uuid

import httpx
from pydantic import BaseModel, Field, SecretStr, ValidationError, field_validator


URL = "https://postman-echo.com"
TIMEOUT = 5.0


class GatewayConfig(BaseModel):
    base_url: str = URL
    timeout: float = TIMEOUT
    api_key: SecretStr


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


def post_idempotent(
    api_key: str,
    amount: float,
    currency: str,
    idempotency_key: str | None = None,
) -> dict:
    key = idempotency_key or str(uuid.uuid4())
    headers = {
        "X-API-Key": api_key,
        "Idempotency-Key": key,
    }
    payload = {"amount": amount, "currency": currency}
    with httpx.Client(base_url=URL, timeout=TIMEOUT, headers=headers) as client:
        response = client.post("/post", json=payload)
        response.raise_for_status()
        return response.json()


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


if __name__ == "__main__":
    print(get_request())
    print(get_json(query="exec"))
    print(post_request(message="update", amount=23.1))
    print(get_json_headers(api_key="123.123.20.1"))
    print(check_status(status=200))
    print(check_status(status=401))
    print(get_session(api_key="123.123.10.1"))
    print(post_session(api_key="123.123.10.1", amount=150.0, currency="EUR"))
    print(post_validated(api_key="123.123.10.1", amount=150.0, currency=" eur "))
    print(safe_post_validated(api_key="123.123.10.1", amount=-10.0, currency="EUR"))
    print(post_idempotent(api_key="123.123.10.1", amount=150.0, currency="EUR"))

    config = GatewayConfig(api_key="123.123.10.1")
    print(config)
    print(configured_get(config=config))