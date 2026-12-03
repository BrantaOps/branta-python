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

## Per-call options

`verify`, `add_payment`, and `is_api_key_valid` take an optional `BrantaApiOptions` (`environment`, `api_key`) that overrides the constructor for that call.

[Changelog](CHANGELOG.md)
