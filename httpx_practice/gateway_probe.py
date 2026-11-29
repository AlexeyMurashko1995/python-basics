import httpx


def get_request() -> int:
    url = "https://postman-echo.com/get"
    timeout = 5.0
    response = httpx.get(url=url, timeout=timeout)
    return response.status_code


def get_json(query: str) -> dict:
    url = "https://postman-echo.com/get"
    timeout = 5.0
    params = {"q": query}
    response = httpx.get(url=url, timeout=timeout, params=params)
    return response.json()


def post_request(message: str, amount: float) -> dict:
    url = "https://postman-echo.com/post"
    timeout = 5.0
    payload = {"message": message, "amount": amount}
    response = httpx.post(url=url, timeout=timeout, json=payload)
    return response.json()


if __name__ == "__main__":
    print(get_request())
    print(get_json(query="exec"))
    print(post_request(message="update", amount=23.1))