"""Ottimate tap class."""

from __future__ import annotations

from typing import Any

from hotglue_singer_sdk import Stream, Tap
from hotglue_singer_sdk import typing as th
from hotglue_singer_sdk.authenticators import OAuthAuthenticator
from typing_extensions import override

from tap_ottimate.auth import OttimateAuthenticator
from tap_ottimate.streams import (
    AccountsStream,
    CompaniesStream,
    DimensionsStream,
    InvoicesStream,
    LocationsStream,
    PaymentsStream,
    VendorsStream,
)

STREAM_TYPES = [
    AccountsStream,
    CompaniesStream,
    LocationsStream,
    VendorsStream,
    DimensionsStream,
    InvoicesStream,
    PaymentsStream,
]


class TapOttimate(Tap):
    """Singer tap for Ottimate."""

    name = "tap-ottimate"

    config_jsonschema = th.PropertiesList(
        th.Property("client_id", th.StringType, required=True, description="OAuth client ID"),
        th.Property(
            "client_secret", th.StringType, required=True, description="OAuth client secret"
        ),
        th.Property(
            "api_key", th.StringType, required=True, description="Ottimate account API key"
        ),
        th.Property(
            "api_url",
            th.StringType,
            default="https://api.ottimate.com/v1",
            description="API base URL. Sandbox: https://sandbox-api.ottimate.com/v1",
        ),
        th.Property(
            "start_date",
            th.DateTimeType,
            description="Earliest last-modified date to sync for invoices and vendors",
        ),
        th.Property(
            "invoice_status",
            th.StringType,
            default="ready-for-export",
            description=(
                "Comma-separated invoice statuses to sync (processing, needs-attention, "
                "pending-approval, ready-for-export, exported, inactive). Empty syncs all."
            ),
        ),
    ).to_dict()

    @override
    def discover_streams(self) -> list[Stream]:
        return [stream_class(tap=self) for stream_class in STREAM_TYPES]

    @classmethod
    def access_token_support(
        cls,
        connector: Any = None,
    ) -> tuple[type[OAuthAuthenticator], str]:
        api_url = "https://api.ottimate.com/v1"
        if connector is not None:
            api_url = connector.config.get("api_url", api_url)
        return OttimateAuthenticator, f"{api_url.rstrip('/')}/oauth/token"


if __name__ == "__main__":
    TapOttimate.cli()
