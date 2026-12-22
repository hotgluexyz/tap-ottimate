"""Ottimate Authentication."""

from __future__ import annotations

import requests
from hotglue_etl_exceptions import InvalidCredentialsError
from hotglue_singer_sdk.authenticators import OAuthAuthenticator, SingletonMeta
from hotglue_singer_sdk.helpers._util import utc_now
from typing_extensions import override


class OttimateAuthenticator(OAuthAuthenticator, metaclass=SingletonMeta):
    """OAuth2 client-credentials authenticator for Ottimate.

    Ottimate issues tokens from client credentials alone, so the token is always
    requested directly instead of through the Hotglue access-token API. The token
    request and every API request also need the account's ``X-API-Key`` header.
    """

    @override
    @property
    def oauth_request_body(self) -> dict:
        return {
            "grant_type": "client_credentials",
            "client_id": self.config["client_id"],
            "client_secret": self.config["client_secret"],
            "scope": "accounts.can_access_dashboard",
        }

    @override
    @property
    def auth_headers(self) -> dict:
        headers = super().auth_headers
        headers["X-API-Key"] = self.config["api_key"]
        return headers

    @override
    def update_access_token(self) -> None:
        request_time = utc_now()
        response = requests.post(
            self.auth_endpoint,
            data=self.oauth_request_body,
            headers={"X-API-Key": self.config["api_key"]},
            timeout=60,
        )
        if not response.ok:
            raise InvalidCredentialsError(
                f"Failed Ottimate OAuth login ({response.status_code}): {response.text}"
            )
        token = response.json()
        self.access_token = token["access_token"]
        self.expires_in = int(token.get("expires_in") or 3600) + int(request_time.timestamp())
        self.last_refreshed = request_time
