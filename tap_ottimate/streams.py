"""Stream type classes for tap-ottimate."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import requests
from hotglue_singer_sdk import typing as th
from typing_extensions import override

from tap_ottimate.client import OttimateStream

# A schema-less object: kept as-is because the SDK does not conform nested values.
FreeObject = th.CustomType({"type": ["object", "null"]})

USER = th.ObjectType(
    th.Property("id", th.IntegerType),
    th.Property("email", th.StringType),
    th.Property("first_name", th.StringType),
    th.Property("last_name", th.StringType),
)


class AccountsStream(OttimateStream):
    """Accounts the OAuth client can access. Parent of companies and locations."""

    name = "accounts"
    path = "/accounts"
    primary_keys = ["id"]
    replication_key = None
    schema = th.PropertiesList(
        th.Property("id", th.StringType),
        th.Property("name", th.StringType),
        th.Property("created_date_utc", th.DateTimeType),
        th.Property("company_count", th.IntegerType),
        th.Property("location_count", th.IntegerType),
    ).to_dict()

    @override
    def get_child_context(self, record: dict, context: dict | None) -> dict:
        return {"account_id": record["id"]}


class CompaniesStream(OttimateStream):
    """Companies of an account. Its id is the ``ottimate_company_id`` used elsewhere."""

    name = "companies"
    path = "/accounts/{account_id}/companies"
    primary_keys = ["id"]
    replication_key = None
    parent_stream_type = AccountsStream
    schema = th.PropertiesList(
        th.Property("id", th.IntegerType),
        th.Property("name", th.StringType),
        th.Property("account_id", th.StringType),
        th.Property("location_count", th.IntegerType),
    ).to_dict()

    @override
    def post_process(self, row: dict, context: dict | None = None) -> dict:
        row["account_id"] = context["account_id"]
        return row

    @override
    def get_child_context(self, record: dict, context: dict | None) -> dict:
        return {"ottimate_company_id": record["id"]}


class LocationsStream(OttimateStream):
    """Active locations across every company in an account."""

    name = "locations"
    path = "/accounts/{account_id}/locations"
    primary_keys = ["id"]
    replication_key = None
    parent_stream_type = AccountsStream
    schema = th.PropertiesList(
        th.Property("id", th.IntegerType),
        th.Property("name", th.StringType),
        th.Property("company", th.StringType),
        th.Property("company_id", th.IntegerType),
        th.Property("location_group", th.StringType),
        th.Property("uses_approval", th.BooleanType),
    ).to_dict()


class VendorsStream(OttimateStream):
    """Accounting vendors, synced per company by last modified date."""

    name = "vendors"
    path = "/vendors"
    records_jsonpath = "$.vendors[*]"
    primary_keys = ["id"]
    replication_key = "last_modified_date_utc"
    parent_stream_type = CompaniesStream
    schema = th.PropertiesList(
        th.Property("id", th.IntegerType),
        th.Property("ottimate_company_id", th.IntegerType),
        th.Property("company_name", th.StringType),
        th.Property("erp_vendor_id", th.StringType),
        th.Property("erp_vendor_name", th.StringType),
        th.Property("email", th.StringType),
        th.Property("phone", th.StringType),
        th.Property("net_terms", th.StringType),
        th.Property("payment_method", th.StringType),
        th.Property("address_line_1", th.StringType),
        th.Property("address_line_2", th.StringType),
        th.Property("city", th.StringType),
        th.Property("state", th.StringType),
        th.Property("zipcode", th.StringType),
        th.Property("last_modified_date_utc", th.DateTimeType),
    ).to_dict()

    @override
    def get_url_params(self, context: dict | None, next_page_token: Any) -> dict[str, Any]:
        params = super().get_url_params(context, next_page_token)
        params["ottimate_company_id"] = context["ottimate_company_id"]
        start = self.get_starting_timestamp(context)
        if start:
            params["last_modified_date_from_utc"] = start.isoformat()
        return params


class DimensionsStream(OttimateStream):
    """GL accounts, locations, departments and other coding dimensions, per company."""

    name = "dimensions"
    path = "/dimensions"
    records_jsonpath = "$.dimensions[*]"
    primary_keys = ["id"]
    replication_key = None
    parent_stream_type = CompaniesStream
    schema = th.PropertiesList(
        th.Property("id", th.StringType),
        th.Property("name", th.StringType),
        th.Property("erp_type", th.StringType),
        th.Property("ottimate_type", th.StringType),
        th.Property("code", th.StringType),
        th.Property("reference_id", th.StringType),
        th.Property("erp_dimension_id", th.StringType),
        th.Property("ottimate_company_id", th.IntegerType),
    ).to_dict()

    @override
    def get_url_params(self, context: dict | None, next_page_token: Any) -> dict[str, Any]:
        params = super().get_url_params(context, next_page_token)
        params["ottimate_company_id"] = context["ottimate_company_id"]
        return params


class InvoicesStream(OttimateStream):
    """Invoices with line items, by last modified date.

    ``expand=items`` only accepts a 30-day date window, so the sync walks from the
    bookmark to now in 30-day windows and pages within each window. The token is
    ``(window_start, page)``.
    """

    name = "invoices"
    path = "/invoices"
    primary_keys = ["id"]
    replication_key = "last_modified_date_utc"
    window = timedelta(days=30)
    schema = th.PropertiesList(
        th.Property("id", th.StringType),
        th.Property("invoice_number", th.StringType),
        th.Property("type", th.StringType),
        th.Property("ottimate_vendor_id", th.IntegerType),
        th.Property("ottimate_vendor_name", th.StringType),
        th.Property("erp_vendor_id", th.StringType),
        th.Property("erp_vendor_name", th.StringType),
        th.Property("ottimate_location_id", th.StringType),
        th.Property("ottimate_location_name", th.StringType),
        th.Property("invoice_date", th.StringType),
        th.Property("due_date", th.StringType),
        th.Property("posting_date", th.StringType),
        th.Property("total_amount", th.NumberType),
        th.Property("total_tax", th.NumberType),
        th.Property("outstanding_balance", th.NumberType),
        th.Property("currency", th.StringType),
        th.Property("status", th.StringType),
        th.Property("sub_status", th.StringType),
        th.Property("payment_status", th.StringType),
        th.Property("po_match_state", th.StringType),
        th.Property("purchase_order", th.StringType),
        th.Property("error", th.StringType),
        th.Property("has_unmatched_items", th.BooleanType),
        th.Property("has_price_variance", th.BooleanType),
        th.Property(
            "on_hold",
            th.ObjectType(
                th.Property("is_held", th.BooleanType),
                th.Property("reason", th.StringType),
            ),
        ),
        th.Property("created_at_utc", th.DateTimeType),
        th.Property("approved_date_utc", th.DateTimeType),
        th.Property("exported_date_utc", th.DateTimeType),
        th.Property("last_modified_date_utc", th.DateTimeType),
        th.Property("last_modified_user", USER),
        th.Property("url", th.StringType),
        th.Property(
            "images",
            th.ArrayType(
                th.ObjectType(
                    th.Property("id", th.IntegerType),
                    th.Property("url", th.StringType),
                )
            ),
        ),
        th.Property("custom_fields", FreeObject),
        th.Property("dimensions", FreeObject),
        th.Property(
            "items",
            th.ArrayType(
                th.ObjectType(
                    th.Property("id", th.StringType),
                    th.Property("ottimate_item_id", th.StringType),
                    th.Property("name", th.StringType),
                    th.Property("display_name", th.StringType),
                    th.Property("sku", th.StringType),
                    th.Property("type", th.StringType),
                    th.Property("quantity", th.NumberType),
                    th.Property("unit", th.StringType),
                    th.Property("unit_price", th.NumberType),
                    th.Property("line_total", th.NumberType),
                    th.Property("charge_type", th.StringType),
                    th.Property("is_taxed", th.BooleanType),
                    th.Property("pack_size", th.StringType),
                    th.Property("uom", th.StringType),
                    th.Property("catalog_entry", FreeObject),
                    th.Property("custom_fields", FreeObject),
                    th.Property("dimensions", FreeObject),
                )
            ),
        ),
    ).to_dict()

    @override
    def get_url_params(self, context: dict | None, next_page_token: Any) -> dict[str, Any]:
        if next_page_token:
            start, page = next_page_token
        else:
            start = self.get_starting_timestamp(context) or datetime(2000, 1, 1)
            start, page = (start if start.tzinfo else start.replace(tzinfo=timezone.utc)), 1
        self._window_start = start
        params = {
            "page": page,
            "limit": self.page_size,
            "expand": "items",
            "last_modified_date_from_utc": start.isoformat(),
            "last_modified_date_to_utc": (start + self.window).isoformat(),
        }
        if self.config.get("invoice_status"):
            params["status"] = self.config["invoice_status"]
        return params

    @override
    def get_next_page_token(self, response: requests.Response, previous_token: Any) -> Any:
        start = self._window_start
        if self.has_more_pages(response):
            return (start, (previous_token[1] if previous_token else 1) + 1)
        next_start = start + self.window
        if next_start >= datetime.now(timezone.utc):
            return None
        return (next_start, 1)


class PaymentsStream(OttimateStream):
    """Payments with their invoices. The list has no modified date, so it is full table."""

    name = "payments"
    path = "/payments/payment"
    primary_keys = ["id"]
    replication_key = None
    schema = th.PropertiesList(
        th.Property("id", th.StringType),
        th.Property("payment_method", th.StringType),
        th.Property("status", th.StringType),
        th.Property("last_error", th.StringType),
        th.Property("erp_vendor_id", th.StringType),
        th.Property("company_id", th.IntegerType),
        th.Property("location_id", th.IntegerType),
        th.Property("scheduled_date", th.StringType),
        th.Property("memo", th.StringType),
        th.Property("payment_number", th.StringType),
        th.Property("expected_delivery_date", th.StringType),
        th.Property("exported_date_utc", th.DateTimeType),
        th.Property("export_status", th.StringType),
        th.Property(
            "invoices",
            th.ArrayType(
                th.ObjectType(
                    th.Property("id", th.IntegerType),
                    th.Property("invoice_number", th.StringType),
                    th.Property("date", th.StringType),
                    th.Property("total_amount", th.StringType),
                    th.Property("currency", th.StringType),
                    th.Property("notes", th.StringType),
                )
            ),
        ),
    ).to_dict()

    @override
    def get_url_params(self, context: dict | None, next_page_token: Any) -> dict[str, Any]:
        params = super().get_url_params(context, next_page_token)
        params["expand"] = "invoices"
        return params
