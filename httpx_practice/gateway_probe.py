import httpx


URL = "https://postman-echo.com"
TIMEOUT = 5.0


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


if __name__ == "__main__":
    print(get_request())
    print(get_json(query="exec"))
    print(post_request(message="update", amount=23.1))
    print(get_json_headers(api_key="123.123.20.1"))
    print(check_status(status=200))
    print(check_status(status=401))