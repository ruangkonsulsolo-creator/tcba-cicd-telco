"""HTTP GET dengan retry sederhana (Yahoo kadang membalas 429)."""

import time

import requests

from .config import HTTP_TIMEOUT, USER_AGENT


def get(url: str, params: dict | None = None, retries: int = 3, backoff: float = 2.0) -> requests.Response:
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            r = requests.get(url, params=params, timeout=HTTP_TIMEOUT, headers={"User-Agent": USER_AGENT})
            if r.status_code in (429, 500, 502, 503, 504):
                raise requests.HTTPError(f"HTTP {r.status_code}", response=r)
            r.raise_for_status()
            return r
        except requests.RequestException as e:
            last_err = e
            if attempt < retries - 1:
                time.sleep(backoff * (attempt + 1))
    raise RuntimeError(f"Gagal mengambil {url}: {last_err}")
