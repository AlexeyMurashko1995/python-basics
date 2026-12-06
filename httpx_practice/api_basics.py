import httpx


def check_health(url: str) -> int:
    timeout = 5.0
    response = httpx.get(url=url, timeout=timeout)
    return response.status_code


if __name__ == "__main__":
    print(check_health(url="https://postman-echo.com/get"))