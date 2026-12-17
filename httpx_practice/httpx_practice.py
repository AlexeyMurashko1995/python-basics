import httpx


def get_data(url):
    response = httpx.get(url)
    return response.json()