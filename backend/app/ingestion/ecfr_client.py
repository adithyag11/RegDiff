"""Thin client for the public eCFR API (https://www.ecfr.gov/developers/documentation/api/v1).

No API key required. Two endpoints matter for this project:
- structure: the part/subpart/section tree as of a given date
- full: the full XML text of a part as of a given date

Because eCFR lets you fetch the same part "as of" any historical date, this doubles as our
change-detection data source: fetch the same part at two dates and diff the returned XML.
"""

from __future__ import annotations

import httpx

BASE_URL = "https://www.ecfr.gov/api/versioner/v1"


class ECFRClient:
    def __init__(self, timeout: float = 30.0) -> None:
        self._client = httpx.Client(timeout=timeout, headers={"Accept-Encoding": "gzip"})

    def get_structure(self, date: str, title: int) -> dict:
        resp = self._client.get(f"{BASE_URL}/structure/{date}/title-{title}.json")
        resp.raise_for_status()
        return resp.json()

    def get_full_text_xml(self, date: str, title: int, part: str) -> str:
        resp = self._client.get(
            f"{BASE_URL}/full/{date}/title-{title}.xml",
            params={"part": part},
        )
        resp.raise_for_status()
        return resp.text

    def get_title_versions(self, title: int) -> dict:
        resp = self._client.get(f"{BASE_URL}/versions/title-{title}.json")
        resp.raise_for_status()
        return resp.json()

    def close(self) -> None:
        self._client.close()
