# Branta Python SDK

Python SDK published on PyPI as `branta`. Consumers (wallets, platforms, parent platforms) call `BrantaService` to look up or post payments to Branta. `README.md` is the install, constructor, and samples guide.

## Behavior contract

What `verify` returns and how native ETH, ERC-681, Solana Pay, `tron:`, and `ton://transfer` URIs and Spark invoices are parsed: [Status rules](https://developer.branta.pro/setup/send/status-rules). Which rails encrypt with what key: [Encryption](https://developer.branta.pro/setup/receive/encryption). Send handling is on [Send](https://developer.branta.pro/setup/send), and the type list on [Destination types](https://developer.branta.pro/destination-types). Do not restate them here. Change the docs first, then the SDK.

Invariants that break silently. Check them before you change `verify` or `addPayment`:

- A raw on-chain address (including `tb1` / `bcrt1` / bare `0x`) is `unknown` and does not GET.
- A swapped address is `tampered`. `unknown`, `tampered`, and `incomplete` are returned, never thrown.
- The token is `matchedDestinations[].type`, never the URI scheme.
- A logo-domain mismatch throws. Every other lookup failure is a status.
- `addPayment` encrypts a copy and leaves the caller's `Payment` unchanged.
- The payment POST sends `X-Branta-SDK: <language>/<version>`. A GET never does. [SDK header](https://developer.branta.pro/tech/api/receive#sdk-header)
- `tests/fixtures/native-eth-uris.json` is the native ETH URI vector list shared by every Branta SDK. Change a vector in all of them together.
- `tests/fixtures/spark-invoices.json` is the Spark invoice list shared by every Branta SDK: parse vectors (what is and is not an invoice) and the derived-key vector (secret and ciphertext). Change a vector in all of them together.
- `tests/fixtures/brand-lookups.json` is the shared-key brand lookup list shared by every Branta SDK: the raw GET body and what `verify` must expose. Change a case in all of them together.
- Keep parity with every 4.x Branta SDK. A public method added or changed here is mirrored in each of them.

## Python specifics

- The contract's names are snake_case here: `add_payment`, `matched_destinations`, `verify_url`.
- `Destination.id` is sent as `zk_id`. `zk: true` is always sent.
- `verify` parses first. Multi-value payloads go through `QRParser` whether they came from a scan or a paste.
- `DestinationType` is only what `add_payment` accepts. There is no `usdc_ton`. It waits on a named TON USDC jetton master.
- `PaymentBuilder.set_brand` and `Payment.brand` are the names. The wire field is `brand`; never send `child_platform`. `set_child_platform`, `Payment.child_platform`, and the `child_platform` field were removed in 5.0. Do not read it from a response.
- API keys are `branta_live_<hex>` (Production), `branta_staging_<hex>` (Staging) or `branta_dev_<hex>` (Localhost). A key whose prefix names another environment than the one set makes `add_payment` raise `BrantaPaymentException` with `reason` `BrantaPaymentExceptionReason.ApiKeyWrongEnvironment`, and `is_api_key_valid` return `False`, before any request. A key with no known prefix is not checked. `verify` uses no key and is not checked.
- `BrantaEnvironmentUrls` uses the API hosts (`api.branta.pro`, `api.staging.branta.pro`). `timeout_seconds` on `BrantaService` and `BrantaClient` sets the per-call limit (default 30).
- Do not reintroduce `BrantaClientOptions`, `PrivacyMode`, `BrantaServerBaseUrl`, `set_zk`, or `get_payments_by_qr_code`.

## Package layout

- `branta/__init__.py` — public export (`BrantaService`, `PaymentBuilder`, `DestinationType`, `BrantaEnvironment`, `VerifyResult`, `BrantaApiOptions`, exceptions)
- `branta/service.py` — `BrantaService` (encrypt/decrypt around HTTP). `client.py` is the raw HTTP layer; do not call it from consumer code
- `tests/` — unit tests mock the client; live lookups / multi-rail round-trips / combos run only when `BRANTA_RUN_INTEGRATION=1` (API key required for write tests)

## Setup

```bash
pip install -e ".[dev]"
```

## Commands

- `pytest tests/` — unit tests; live lookups skipped unless `BRANTA_RUN_INTEGRATION=1`
- `BRANTA_RUN_INTEGRATION=1 pytest tests/test_integration.py` — live Guardrail lookups
- `BRANTA_RUN_INTEGRATION=1 BRANTA_API_KEY=… pytest tests/` — include multi-rail round-trips and live combos
- `coverage run -m pytest tests/ && coverage report` — with coverage

## Conventions

- Async throughout — `BrantaService` and `BrantaClient` methods are `async def`.
- Python snake_case for public attributes and methods.
- `BrantaService` takes one `BrantaApiOptions` (`environment`, `api_key`, `hmac_secret`). `hmac_secret` signs `POST /v2/payments` for platforms with Require HMAC on; it is not deprecated. Inject `client`, `aes_encryption`, and `secret_generator` as keyword arguments in tests.
- The public API is whatever `branta/__init__.py` exports. The rail tables (`EVM_TOKEN_RAILS`, `evm_token_type`, `SOLANA_TOKEN_RAILS`, `solana_token_type`, `TRON_TOKEN_RAILS`, `tron_token_type`, `is_tron_type`, `TON_TOKEN_RAILS`, `ton_token_type`, `is_ton_type`) and `is_secret_key_address_type` stay internal.
