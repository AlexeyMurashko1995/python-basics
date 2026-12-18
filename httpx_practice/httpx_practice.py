import httpx


def get_data(url):
    response = httpx.get(url)
    return response.json()


def send_data(url, data):
    response = httpx.post(url, json=data)
    return response.json()


def update_data(url, data):
    response = httpx.put(url, json=data)
    return response.json()
