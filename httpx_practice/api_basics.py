import httpx


TIMEOUT = 5.0


def check_health(url: str) -> int:
    response = httpx.get(url=url, timeout=TIMEOUT)
    return response.status_code


def send_payment(url: str, api_key: str, amount: float) -> dict | None:
    headers = {"X-API-Key": api_key}
    payload = {"amount": amount, "currency": "PLN"}
    try:
        response = httpx.post(url=url, headers=headers, json=payload, timeout=TIMEOUT)
        response.raise_for_status()
        return response.json()
    except httpx.HTTPStatusError as err:
        print(f"Error: {err.response.status_code}")
        return None
    except httpx.RequestError as err:
        print(f"Error: {err}")
        return None


if __name__ == "__main__":
    print(check_health(url="https://postman-echo.com/get"))
    print(send_payment(url="https://postman-echo.com/post", api_key="test_key_123", amount=150.0))
    print(send_payment(url="https://postman-echo.com/status/401", api_key="test_key_123", amount=150.0))