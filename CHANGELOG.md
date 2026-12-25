# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [5.0.1] - 2026-12-25

### Fixed
- `verify_url` no longer carries a readable destination. Opening the link sends its path to Branta. A bolt11, Ark, silent payment, or Spark invoice now links its encrypted value instead of the readable one, including on `incomplete`. An `ethereum:`, `solana:`, `tron:`, or `ton:` URI that the SDK cannot bind used to put the whole URI in the link, including any `branta_secret` in it. A result with nothing safe to link, such as a raw on-chain address, now has an empty `verify_url`, so show no link for it.

## [5.0.0] - 2026-12-22

Upgrading from 4.x: see [Upgrading from 4.x](README.md#upgrading-from-4x).

### Changed
- `BrantaEnvironment.Production` and `BrantaEnvironment.Staging` now point at the API hostnames, `https://api.branta.pro` and `https://api.staging.branta.pro`, instead of `guardrail.branta.pro` and `staging.guardrail.branta.pro`. The API is the same, so nothing changes for callers except the host that `verify_url` and hosted logo URLs carry. If you sign requests yourself, sign the host you send to. The old hosts keep serving the API, so an older SDK version keeps working.

### Added
- The SDK checks the API key's environment prefix (`branta_live_`, `branta_staging_`, `branta_dev_`) against the configured `environment`. A mismatch makes `add_payment` raise `BrantaPaymentException` with the new `reason` `BrantaPaymentExceptionReason.ApiKeyWrongEnvironment` (`api_key_wrong_environment`) before any request, and `is_api_key_valid` return `False` without a request. The message names both environments and never contains the key. Keys with no recognized prefix, which are all keys issued before prefixes existed, are not checked. `verify` does not use a key and is unchanged.
- `BrantaPaymentException.reason` (default `None`) and `BrantaPaymentExceptionReason`, both exported from `branta`.
- `timeout_seconds` on `BrantaService` and `BrantaClient` sets the wall-clock limit for each HTTP call, in seconds. The default is still 30. A value that is not a positive, finite number raises `ValueError` when the service is created.

### Removed
- **Breaking:** `PaymentBuilder.set_child_platform` and `Payment.child_platform`, deprecated since `brand` was added in 4.5.0. Use `set_brand` and `Payment.brand`.
- The SDK no longer reads `child_platform` from a response. Only `brand` is read. A response that still carries `child_platform` has it ignored, so it is not exposed on `Payment` and its logo URLs are not checked. The SDK has not sent `child_platform` since 4.5.0.

## [4.8.0] - 2026-12-07

### Added
- `DestinationType.SparkInvoice` (`spark_invoice`) for Spark invoices, for sats or a Spark token such as USDB. It is a derived-key type like bolt11: `add_payment` encrypts it with the SHA-256 of the lowercased invoice, and `verify` looks it up from the invoice alone. The invoice is not decoded, so the asset and amount are not read.
- `verify` accepts a bare Spark invoice: one of `spark1`, `sparkrt1`, `sparkt1`, `sparks1`, or `sparkl1`, then only Bech32 characters, in any letter case, and more than 100 characters.
  - `unknown`, with no lookup: a Spark address (68 to 70 characters, an identity key with no signature), a `spark:` URI, or any string that is not a bare invoice.
  - `add_payment` throws for a `spark_invoice` destination that is not an invoice.

## [4.7.0] - 2026-12-05

### Added
- `DestinationType.EthEthereum` (`eth_ethereum`) for native ETH on Ethereum mainnet. `add_payment` encrypts it with a random secret like every other secret-key type.
- `verify` accepts native ETH transfer URIs: `ethereum:<0x address>@1?value=<wei>&branta_id=<id>&branta_secret=<secret>`.
  - The URI selects only `eth_ethereum`. The recipient is the path, matched with case ignored, like a token recipient. `value`, `gas`, `gasLimit`, and `gasPrice` are not bound.
  - `unknown`, with no lookup: no chain id, any chain id other than exactly `@1` (including `@01`), a function or any other path segment (`/transfer`, `;key=value`), an ENS name or `pay-` form, a recipient that is not a lowercase `0x` plus 40 hex characters (`0X…` and percent-encoded forms are `unknown`), or an `address` query key in any letter case. A bare `0x…` address is still `unknown`.
- `verify` accepts `ton://transfer` jetton transfer URIs for USDT on TON (`usdt_ton`): `ton://transfer/<recipient>?jetton=<master>&branta_id=<id>&branta_secret=<secret>`.
  - The `jetton` master selects the type. The recipient is the bound value, matched as the exact string. Both are case-sensitive, so another form of the same wallet (`UQ…` for `EQ…`) is `tampered`. `amount`, `text`, `bin`, and `exp` are not bound.
  - `unknown`, with no lookup: no `jetton` (native Toncoin), an unlisted master, a host other than lowercase `transfer`, userinfo or a port before the path (`ton://x@transfer/…`, `ton://transfer:80/…`), a `..` or `.` segment, or a recipient that is not a 48-character base64url address.

## [4.6.0] - 2026-12-02

### Added
- `verify` accepts `tron:` transfer URIs for USDT on Tron (`usdt_tron`): `tron:<recipient>?token=<contract>&branta_id=<id>&branta_secret=<secret>`.
  - The `token` contract selects the type. The recipient is the bound value. Both are case-sensitive. `amount` is not bound.
  - `unknown`, with no lookup: no `token` (native TRX), an unlisted contract, or a recipient that is not a 34-character Tron address.

## [4.5.0] - 2026-12-01

### Added
- `verify` accepts Solana Pay transfer URIs for USDT and USDC on Solana (`usdt_solana`, `usdc_solana`): `solana:<recipient>?spl-token=<mint>&amount=<decimal>&branta_id=<id>&branta_secret=<secret>`.
  - The `spl-token` mint selects the type. The recipient is the bound value. Both are case-sensitive. `amount` is not bound.
  - `unknown`, with no lookup: no `spl-token` (native SOL), an unlisted mint, or a transaction-request URL.
- `PaymentBuilder.set_brand(name, logo_url, logo_light_url)` and `Payment.brand`. A brand is the payee a shared-key platform tags a payment with.

### Deprecated
- `PaymentBuilder.set_child_platform` (emits `DeprecationWarning`) and `Payment.child_platform`. Use `set_brand` / `brand`. Both still work and map to `brand`. Responses that carry `child_platform` still parse, and `child_platform` mirrors `brand`.

### Changed
- `add_payment` now sends `brand` and never `child_platform`.
- Logo-domain mismatch errors on a brand name the field `brand.logo_url` / `brand.logo_light_url`.
- `POST /v2/payments` now sends an `X-Branta-SDK` header (language and SDK version). GETs are unchanged.

### Documentation
- `hmac_secret` is documented. It signs `add_payment` for platforms with Require HMAC on. The README links to the HMAC signing docs.

## [4.4.0] - 2026-11-17

### Added
- `usdt_base`, `usdc_base`, `usdt_arbitrum`, and `usdc_arbitrum`. `add_payment` encrypts them with the same UUID secret as the other stablecoin address rails.

### Changed
- `verify` now takes EVM USDT and USDC as ERC-681 `ethereum:<token-contract>@<chain-id>/transfer?address=<deposit>&uint256=<amount>`, plus `branta_id` and `branta_secret`. The chain id and token contract select one destination type. `uint256` is not part of the match.
- A URI that cannot be parsed is `unknown`. `verify` does not raise for it.

### Removed
- **Breaking:** `verify` no longer accepts `pol:`, `eth:`, `bsc:`, `tron:`, `ton:`, or `sol:`. These return `unknown` without a lookup. Switch EVM stablecoin QR codes to the ERC-681 form above.
- `add_payment` still encrypts `usdt_tron`, `usdt_ton`, `usdt_solana`, and `usdc_solana`. They have no verify URI.

## [4.3.1] - 2026-11-13

### Fixed
- HTTP calls (GET, POST, health-check) use a 30s `aiohttp` timeout. A verify GET that times out returns `incomplete`.

### Notes
- Not published to PyPI on its own. These changes shipped in 4.4.0.

## [4.3.0] - 2026-11-12

### Added
- Multi-rail stablecoin destination types for `add_payment` / `verify`: `usdt_ethereum`, `usdc_ethereum`, `usdt_bsc`, `usdc_bsc`, `usdt_tron`, `usdt_ton`, `usdt_solana`, `usdc_solana`.
- Chain URI schemes `eth:`, `bsc:`, `tron:`, `ton:`, and `sol:` follow the existing `pol:` pattern: secret-key encrypt, match-if-any within the scheme family, token on the matched destination type. Bare addresses remain `unknown`.

### Changed
- Package entry exports only the consumer surface. Rail-family helpers (`SECRET_KEY_URI_FAMILIES`, per-family tuples, `is_secret_key_address_type`, and the former `is_polygon_evm_destination_type`) stay internal — import `DestinationType` from `branta` for POST/verify.

### Notes
- `usdc_ton` is deferred until a platform names a concrete TON USDC jetton.

## [4.2.0] - 2026-11-10

### Added
- `DestinationType.UsdtPolygon` for Polygon USDT. `add_payment` encrypts the recipient with a random secret (same pattern as bitcoin). `verify` parses `pol:` URIs with `branta_id` / `branta_secret`; other query params (`value`, `currency`, `user`) are ignored for binding. A bare `0x` address is `unknown`. EVM address compare is case-insensitive.
- `DestinationType.UsdcPolygon` for Polygon USDC. Same secret-key encrypt / `pol:` verify path as `usdt_polygon`. Token is the destination type on the payment; `pol:` remains the Polygon EVM scheme for both.
- `POLYGON_EVM_DESTINATION_TYPES`, `is_polygon_evm_destination_type`, and `is_secret_key_address_type`.
- `VerifyResult.matched_destinations` on `match` — decrypted rails that bound the scan (token for `pol:` is on `type`).

### Changed
- `verify` of a `pol:` URI binds any Polygon EVM family member whose decrypted address matches (match-if-any).
- `pol:` parsing does not stamp a token `DestinationType` on the QR address. The scheme maps to the Polygon EVM family for verify; the token still comes from the matched payment destination.
- `verify` swap-checks only the secret-key rail family that matches the QR scheme, so a payment with both bitcoin and `usdt_polygon` no longer returns `tampered` for a valid single-rail QR.

## [4.0.1] - 2026-11-01

### Fixed
- `verify_url` fragment names and values are percent-encoded, so a crafted id or secret cannot add parameters.
- `verify()` of a bolt11, Ark, or silent payment is `tampered` when the decrypted plaintext is not the scanned value. Case differences still match.

## [4.0.0] - 2026-11-01

### Removed
- **BREAKING:** `PrivacyMode` and the `privacy` option. Every destination is encrypted. On-chain lookups need `branta_id` / `branta_secret`. bolt11, Ark, and silent payments still resolve from the value.
- **BREAKING:** `PaymentBuilder.set_zk()` and `Destination.is_zk`. `add_destination` assigns `Destination.id`. Guardrail still receives `zk: true` and `zk_id`.
- **BREAKING:** `get_payments` and `get_payments_by_qr_code`. Call `verify(input)` for a QR scan or a paste.
- **BREAKING:** `verify()` returns `VerifyResult` with `status` of `match`, `unknown`, `tampered`, or `incomplete`. A swapped address is `tampered`. `payments` is present only on `match`. `PaymentsResult` and `BrantaPaymentExceptionReason` are gone.
- **BREAKING:** `DestinationType.Bolt12`, `LnUrl`, `TetherAddress`, and `LnAddress`. `DestinationType` is what `add_payment` accepts: `bitcoin_address`, `bolt11`, `ark_address`, `silent_payment`.
- **BREAKING:** `BrantaClientOptions` is `BrantaApiOptions`. `base_url` is `environment`. `BrantaServerBaseUrl` is `BrantaEnvironment`. `default_api_key` is `api_key`.
- **BREAKING:** `QRParseException`, `Payment.btc_pay_server_plugin_version`, and `Payment.get_default_value`.
- **BREAKING:** `BrantaClient`, `QRParser`, `AesEncryption`, and `GuidSecretGenerator` are not part of the public package export. The `branta.v2` package path is gone. Import from `branta`. Guardrail HTTP paths remain `/v2/...`.

### Added
- `verify()` status `incomplete` when the lookup does not finish (5xx, 429, or no network). A 404 is `unknown`.

### Fixed
- `verify()` of a bolt11, Ark, or silent payment is `unknown` unless a destination of that type decrypts.
- `verify()` of `branta_id` / `branta_secret` with no payable destination is `unknown` and does not look the record up.
- A raw on-chain address, including `tb1` / `bcrt1`, is `unknown` and is not fetched.
- `add_payment` encrypts a copy of the caller's `Payment`. A failed post leaves that object reusable, so a retry encrypts the original address or invoice.

### Changed
- `set_description` writes `metadata.description`. The SDK does not POST or GET Guardrail's plaintext `description` field. After metadata decrypt, `payment.description` is lifted from `metadata.description`.

## [3.2.5] - 2026-10-29

### Fixed
- `get_payments_by_qr_code` requires every payable instruction in a QR code to match a decrypted destination before it returns a payment. A swapped address with a rewritten `branta_secret`, an added `lightning`/`ark`/`sp` leg, or a conflicting `bc=`/`tb=` no longer comes back as verified. `bolt12`, `lno=`, `pay=`, and LNURL instructions return no payments (ported from `branta-js` PR #78)

## [3.2.4] - 2026-10-28

### Fixed
- `get_payments_by_qr_code` strips the same control characters as `urlparse` — tab, line feed, and carriage return anywhere, plus leading C0 controls — before it types a QR destination. A control byte inside `bitcoin:` no longer leaves the address untyped, so a swapped address still raises `Tampered`.

## [3.2.3] - 2026-10-28

### Added
- Recognize signet and regtest Ark addresses (`tark1`) as `ark_address`, alongside mainnet `ark1`. Strict-mode hash-ZK lookup and registration treat them the same way as `ark1`.

## [3.2.2] - 2026-09-30

### Fixed
- Fixed a same-origin validation gap: if the first payment in a `get_payments` response had no `platform_logo_url`, validation silently stopped checking every later payment's logo URLs entirely. Logo-URL checks now run independently per payment, and now also cover `platform_logo_light_url`, `parent_platform.logo_url`/`logo_light_url`, and `child_platform.logo_url`/`logo_light_url` (previously only `platform_logo_url` was checked)

## [3.2.1] - 2026-08-29

### Fixed
- `get_payments_by_qr_code` now verifies that the plaintext Bitcoin address parsed from a scanned QR code matches the address decrypted via `branta_id`/`branta_secret`, raising `BrantaPaymentException` with `reason=BrantaPaymentExceptionReason.Tampered` on mismatch. Closes a gap where an attacker could swap the visible address in a `bitcoin:` URI while leaving a legitimate, verified `branta_id`/`branta_secret` pair untouched (ported from `branta-js` 3.2.1)

## [3.2.0] - 2026-06-26

### Added
- `PaymentBuilder.set_child_platform(name, logo_url, logo_light_url)` — allows shared-key platforms to associate a child platform with a payment on POST
- `Payment.child_platform` field (optional `Platform`) to hold the child platform data before submission
- Removed tracked `__pycache__` files and ensured they are covered by `.gitignore`

## [3.1.0] - 2026-06-25

### Added
- Initial release of the Branta Python SDK
- Feature-parity port of `branta-js` 3.1.4 and `branta-dotnet` 3.1.6
- `BrantaService` with `get_payments`, `get_payments_by_qr_code`, `add_payment`, and `is_api_key_valid`
- `PaymentBuilder` fluent builder for constructing `Payment` objects
- `QRParser` for parsing Bitcoin and Lightning URI QR codes
- AES-256-GCM encryption with deterministic and random nonce modes
- Zero-knowledge (ZK) destination support for Bitcoin addresses, BOLT-11, Ark, and silent payments
- Metadata DEK-envelope encryption
- `PrivacyMode.Strict` (default) and `PrivacyMode.Loose` enforcement
- HMAC-SHA256 signing support for parent platform use
- Full type annotations and async/await throughout
- Unit and integration tests with full branch coverage
