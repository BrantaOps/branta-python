# branta

Python SDK for [Branta](https://developer.branta.pro).

Status handling and parent platforms are in the [developer docs](https://developer.branta.pro).

## Install

```bash
pip install branta
```

## Send

```python
import asyncio
from branta import BrantaApiOptions, BrantaEnvironment, BrantaService, VerifyStatus

service = BrantaService(BrantaApiOptions(environment=BrantaEnvironment.Production))


async def main(scanned_or_pasted: str) -> None:
    result = await service.verify(scanned_or_pasted)

    if result.status == VerifyStatus.Match:
        # verified: result.payments, result.matched_destinations, result.verify_url
        pass
    elif result.status == VerifyStatus.Unknown:
        pass
    elif result.status == VerifyStatus.Tampered:
        pass
    elif result.status == VerifyStatus.Incomplete:
        pass


asyncio.run(main("bitcoin:bc1q…?branta_id=…&branta_secret=…"))
```

What to show for each status: [Send](https://developer.branta.pro/setup/send). What produces each status: [Status rules](https://developer.branta.pro/setup/send/status-rules).

## Receive

```python
import asyncio
from branta import BrantaApiOptions, BrantaEnvironment, BrantaService, DestinationType

service = BrantaService(
    BrantaApiOptions(environment=BrantaEnvironment.Production, api_key="<api-key>")
)


async def main() -> None:
    payment = (
        service.create_payment_builder()
        .set_description("Invoice #12345")
        .add_destination("bc1q…", DestinationType.BitcoinAddress)
        .set_ttl(600)  # seconds
        .build()
    )
    result = await service.add_payment(payment)
    # Store result.secret with the invoice. Put branta_id and branta_secret on the QR.
    # Link the sender to result.verify_url.
    print(result.secret, result.verify_url)


asyncio.run(main())
```

`add_payment` accepts the types on [Destination types](https://developer.branta.pro/destination-types).

### Brand

Shared-key platforms can tag a payment with the payee's brand: a name plus optional logo source URLs.

```python
payment = (
    service.create_payment_builder()
    .add_destination("bc1q…", DestinationType.BitcoinAddress)
    .set_brand("Acme", logo_url="https://example.com/logo.png", logo_light_url="https://example.com/logo-light.png")
    .build()
)
```

`add_payment` sends it as `brand`.

### HMAC signing

Create a Secret in Guardrail and set it as `hmac_secret`. The service signs each `add_payment`. Keep it server-side. See [HMAC signing](https://developer.branta.pro/setup/receive/hmac-signing).

```python
service = BrantaService(
    BrantaApiOptions(
        environment=BrantaEnvironment.Production,
        api_key="<api-key>",
        hmac_secret="<secret>",
    )
)
```

### API key and environment

New keys start with `branta_live_` (production) or `branta_staging_` (staging). If the key's prefix does not match the `environment` you set, `add_payment` raises `BrantaPaymentException` with `reason == BrantaPaymentExceptionReason.ApiKeyWrongEnvironment` (`"api_key_wrong_environment"`) before sending anything, and `is_api_key_valid` returns `False`. Keys issued before prefixes existed have none and are not checked.

### Timeout

Each HTTP call stops waiting after 30 seconds. Pass `timeout_seconds` to `BrantaService` to change that. It must be a positive number, or the constructor raises `ValueError`. A lookup that times out is `incomplete`. A post that times out raises.

```python
service = BrantaService(
    BrantaApiOptions(environment=BrantaEnvironment.Production, api_key="<api-key>"),
    timeout_seconds=10,
)
```

## Per-call options

`verify`, `add_payment`, and `is_api_key_valid` take an optional `BrantaApiOptions` (`environment`, `api_key`) that overrides the constructor for that call.

## Upgrading from 4.x

5.0 has three breaking changes. Nothing else in the public API changed, and the wire format is the same.

1. **`child_platform` is gone.** Replace `set_child_platform(...)` with `set_brand(...)`, and read `Payment.brand` instead of `Payment.child_platform`. The SDK no longer reads `child_platform` from a response.
2. **New API hosts.** `BrantaEnvironment.Production` and `Staging` now use `https://api.branta.pro` and `https://api.staging.branta.pro`. If you allow-list outbound hosts, add them. If you sign requests yourself, sign the host you send to. `verify_url` and hosted logo URLs carry the new host. The old hosts keep serving the API.
3. **API keys are checked against the environment.** A key that starts with `branta_live_`, `branta_staging_` or `branta_dev_` must match the `environment` you set. A mismatch raises `api_key_wrong_environment` and `is_api_key_valid` returns `False`, with no request sent. Keys without a prefix are not checked. Use a production key with `Production` and a staging key with `Staging`.

New and optional: `timeout_seconds` on `BrantaService`.

[Changelog](CHANGELOG.md)
