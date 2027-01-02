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


def delete_data(url):
    response = httpx.delete(url)
    return response.status_code


def patch_data(url, data):
    response = httpx.patch(url, json=data)
    return response.json()


def check_status(url):
    response = httpx.head(url)
    return response.status_code


def get_text(url):
    response = httpx.get(url)
    return response.text


def get_with_params(url, params):
    response = httpx.get(url, params=params)
    return response.json()


def get_with_headers(url, headers):
    response = httpx.get(url, headers=headers)
    return response.json()


def get_with_timeout(url, timeout=10.0):
    response = httpx.get(url, timeout=timeout)
    return response.json()


def get_with_redirects(url):
    response = httpx.get(url, follow_redirects=True)
    return str(response.url)


def get_with_auth(url, username, password):
    response = httpx.get(url, auth=(username, password))
    return response.json()


def get_with_cookies(url, cookies):
    response = httpx.get(url, cookies=cookies)
    return response.json()


def send_form_data(url, data):
    response = httpx.post(url, data=data)
    return response.json()


def get_bytes(url):
    response = httpx.get(url)
    return response.content


def get_data_or_raise(url):
    response = httpx.get(url)
    response.raise_for_status()
    return response.json()


def get_header(url, header_name):
    response = httpx.get(url)
    return response.headers.get(header_name)


def get_with_client(url):
    with httpx.Client() as client:
        response = client.get(url)
        return response.json()


def get_with_base_url(base_url, path):
    with httpx.Client(base_url=base_url) as client:
        response = client.get(path)
        return response.json()


def get_elapsed_seconds(url):
    response = httpx.get(url)
    return response.elapsed.total_seconds()


def get_allowed_methods(url):
    response = httpx.options(url)
    return response.headers.get("allow")


def get_http_version(url):
    response = httpx.get(url)
    return response.http_version


def is_success_response(url):
    response = httpx.get(url)
    return response.is_success


def get_redirect_count(url):
    response = httpx.get(url, follow_redirects=True)
    return len(response.history)


def get_encoding(url):
    response = httpx.get(url)
    return response.encoding


def get_reason_phrase(url):
    response = httpx.get(url)
    return response.reason_phrase


def is_redirect_response(url):
    response = httpx.get(url)
    return response.is_redirect


def is_error_response(url):
    response = httpx.get(url)
    return response.is_error


def has_redirect_location(url):
    response = httpx.get(url)
    return response.has_redirect_location


def is_client_error_response(url):
    response = httpx.get(url)
    return response.is_client_error


def is_server_error_response(url):
    response = httpx.get(url)
    return response.is_server_error


def is_informational_response(url):
    response = httpx.get(url)
    return response.is_informational


def get_charset_encoding(url):
    response = httpx.get(url)
    return response.charset_encoding


def get_response_cookies(url):
    response = httpx.get(url)
    return dict(response.cookies)


def get_response_links(url):
    response = httpx.get(url)
    return response.links
