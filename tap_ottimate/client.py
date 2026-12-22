"""REST client and OttimateStream base class."""

from __future__ import annotations

from collections.abc import Iterable
from functools import cached_property
from typing import Any
from urllib.parse import parse_qsl, urlparse

import requests
from hotglue_singer_sdk.authenticators import APIAuthenticatorBase
from hotglue_singer_sdk.helpers.jsonpath import extract_jsonpath
from hotglue_singer_sdk.streams import RESTStream
from typing_extensions import override


class OttimateStream(RESTStream):
    """Base stream for Ottimate's page/limit list endpoints.

    List responses carry ``count``, ``page``, and ``limit``. Requesting a page past
    the last one returns 404 on most endpoints, so pagination stops from ``count``
    and a 404 is read as an empty page.
    """

    records_jsonpath = "$.results[*]"
    page_size = 100

    @override
    @property
    def url_base(self) -> str:
        return self.config.get("api_url", "https://api.ottimate.com/v1").rstrip("/")

    @override
    @cached_property
    def authenticator(self) -> APIAuthenticatorBase:
        authenticator_cls, auth_endpoint = self._tap.access_token_support(self._tap)
        return authenticator_cls(self, auth_endpoint=auth_endpoint)

    @override
    @property
    def http_headers(self) -> dict:
        # 1.1.0 returns accounting vendor ids on invoices (matching GET /vendors).
        return {"X-API-Version": "1.1.0"}

    @override
    def validate_response(self, response: requests.Response) -> None:
        if response.status_code == 404:
            return
        super().validate_response(response)

    @override
    def parse_response(self, response: requests.Response) -> Iterable[dict]:
        if response.status_code == 404:
            return []
        return extract_jsonpath(self.records_jsonpath, input=response.json())

    def has_more_pages(self, response: requests.Response) -> bool:
        if response.status_code == 404:
            return False
        body = response.json()
        # Not every list endpoint echoes page and limit, so fall back to the request's.
        sent = dict(parse_qsl(urlparse(response.request.url).query))
        page = body.get("page") or sent.get("page") or 1
        limit = body.get("limit") or sent.get("limit")
        count = body.get("count")
        if limit is None or count is None:
            return False
        return int(page) * int(limit) < int(count)

    @override
    def get_next_page_token(self, response: requests.Response, previous_token: Any) -> Any:
        if not self.has_more_pages(response):
            return None
        return (previous_token or 1) + 1

    @override
    def get_url_params(self, context: dict | None, next_page_token: Any) -> dict[str, Any]:
        return {"page": next_page_token or 1, "limit": self.page_size}
