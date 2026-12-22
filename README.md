# tap-ottimate

Singer tap for the [Ottimate API](https://docs.ottimate.com), built on the Hotglue Singer SDK.

## Config

| Setting | Required | Description |
| --- | --- | --- |
| `client_id` | yes | OAuth client ID (sensitive) |
| `client_secret` | yes | OAuth client secret (sensitive) |
| `api_key` | yes | Account API key, sent as `X-API-Key` (sensitive) |
| `api_url` | no | Default `https://api.ottimate.com/v1`. Sandbox: `https://sandbox-api.ottimate.com/v1` |
| `start_date` | no | Earliest last-modified date for `invoices` and `vendors` |
| `invoice_status` | no | Comma-separated invoice statuses. Default `ready-for-export` (approved, not yet exported). Empty syncs all. |

Authentication is OAuth client credentials. The tap always requests its own token, since no refresh token is involved.

## Streams

| Stream | Endpoint | Sync |
| --- | --- | --- |
| `accounts` | `GET /accounts` | full |
| `companies` | `GET /accounts/{id}/companies` | full, child of accounts |
| `locations` | `GET /accounts/{id}/locations` (active only) | full, child of accounts |
| `vendors` | `GET /vendors?ottimate_company_id=` | incremental on `last_modified_date_utc`, per company |
| `dimensions` | `GET /dimensions?ottimate_company_id=` | full, per company |
| `invoices` | `GET /invoices?expand=items` | incremental on `last_modified_date_utc`, in 30-day windows (an API limit of `expand=items`) |
| `payments` | `GET /payments/payment?expand=invoices` | full (the list has no modified date) |

Ottimate allows 10,000 requests per API key per day.

## Run

```bash
uv venv --python 3.10 --seed .venv && uv pip install --python .venv/bin/python -e .
mkdir -p .secrets && cd .secrets   # git-ignored
../.venv/bin/tap-ottimate --config config.json --discover > catalog.json
../.venv/bin/tap-ottimate --config config.json --catalog catalog.json > data.singer
```
