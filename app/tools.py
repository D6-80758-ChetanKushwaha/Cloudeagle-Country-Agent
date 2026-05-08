# app/tools/rest_countries.py

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


BASE_URL = "https://restcountries.com/v3.1/name"
_SESSION = requests.Session()
_SESSION.mount(
    "https://",
    HTTPAdapter(
        max_retries=Retry(
            total=2,
            backoff_factor=0.5,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET"],
        )
    ),
)


def get_country_data(country: str):
    url = f"{BASE_URL}/{country}"

    last_timeout = False
    for _ in range(2):
        try:
            response = _SESSION.get(
                url,
                timeout=(5, 20),
                headers={"User-Agent": "CountryInfoAgent/1.0"},
            )
            break
        except requests.exceptions.ReadTimeout:
            last_timeout = True
            continue
        except requests.exceptions.RequestException as exc:
            return {"__error__": f"Country API request failed: {exc}"}
    else:
        if last_timeout:
            return {"__error__": "Country API timed out. Please try again."}
        return {"__error__": "Country API request failed."}

    if response.status_code == 404:
        return None

    if response.status_code != 200:
        return {
            "__error__": f"Country API error: HTTP {response.status_code}."
        }

    data = response.json()

    if not data:
        return None

    return data[0]
