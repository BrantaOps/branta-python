from __future__ import annotations

import json

import pytest

from branta.enums import BrantaEnvironment
from branta.exceptions import BrantaPaymentException, IncompleteError
from branta.options import BrantaApiOptions
from branta.client import BrantaClient
from branta.models import Payment

# Matches BrantaEnvironment.Localhost.
SAME_ORIGIN = "http://localhost:3000"
OTHER_ORIGIN = "https://attacker.example"

DESTINATIONS = [{"value": "test-destination"}]


class _FakeResponse:
    def __init__(self, status: int, body: str) -> None:
        self.status = status
        self._body = body

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300

    async def text(self) -> str:
        return self._body

    async def __aenter__(self) -> "_FakeResponse":
        return self

    async def __aexit__(self, *exc: object) -> bool:
        return False


class _FakeSession:
    def __init__(self, response: _FakeResponse) -> None:
        self._response = response
        self.last_timeout = None
        self.last_headers: dict | None = None
        self.last_body: object = None

    def get(self, url: str, headers: dict | None = None, **kwargs: object) -> _FakeResponse:
        self.last_timeout = kwargs.get("timeout")
        self.last_headers = headers
        return self._response

    def post(self, url: str, headers: dict | None = None, data: object = None, **kwargs: object) -> _FakeResponse:
        self.last_timeout = kwargs.get("timeout")
        self.last_headers = headers
        self.last_body = data
        return self._response


def client_with_response(body: object, status: int = 200) -> BrantaClient:
    text = body if isinstance(body, str) else json.dumps(body)
    session = _FakeSession(_FakeResponse(status, text))
    options = BrantaApiOptions(environment=BrantaEnvironment.Localhost, api_key="key")
    return BrantaClient(default_options=options, session=session)  # type: ignore[arg-type]


async def test_checks_every_payments_logo_not_just_the_first() -> None:
    client = client_with_response(
        [
            {"destinations": DESTINATIONS},
            {"destinations": DESTINATIONS, "platform_logo_url": f"{OTHER_ORIGIN}/logo.png"},
        ]
    )

    with pytest.raises(BrantaPaymentException):
        await client.get_payments("value")


async def test_catches_mismatched_platform_logo_light_url() -> None:
    client = client_with_response(
        [{"destinations": DESTINATIONS, "platform_logo_light_url": f"{OTHER_ORIGIN}/logo-light.png"}]
    )

    with pytest.raises(BrantaPaymentException, match="platform_logo_light_url"):
        await client.get_payments("value")


async def test_catches_mismatched_parent_platform_logo_url() -> None:
    client = client_with_response(
        [{"destinations": DESTINATIONS, "parent_platform": {"logo_url": f"{OTHER_ORIGIN}/logo.png"}}]
    )

    with pytest.raises(BrantaPaymentException, match="parent_platform.logo_url"):
        await client.get_payments("value")


async def test_catches_mismatched_parent_platform_logo_light_url() -> None:
    client = client_with_response(
        [{"destinations": DESTINATIONS, "parent_platform": {"logo_light_url": f"{OTHER_ORIGIN}/logo-light.png"}}]
    )

    with pytest.raises(BrantaPaymentException, match="parent_platform.logo_light_url"):
        await client.get_payments("value")


async def test_catches_mismatched_brand_logo_url() -> None:
    client = client_with_response(
        [{"destinations": DESTINATIONS, "brand": {"logo_url": f"{OTHER_ORIGIN}/logo.png"}}]
    )

    with pytest.raises(BrantaPaymentException, match="brand.logo_url"):
        await client.get_payments("value")


async def test_catches_mismatched_brand_logo_light_url() -> None:
    client = client_with_response(
        [{"destinations": DESTINATIONS, "brand": {"logo_light_url": f"{OTHER_ORIGIN}/logo-light.png"}}]
    )

    with pytest.raises(BrantaPaymentException, match="brand.logo_light_url"):
        await client.get_payments("value")


async def test_post_payment_sends_brand_and_never_child_platform() -> None:
    from branta.models import Destination, Platform

    payment = Payment(
        destinations=[Destination(value="v")], brand=Platform(name="Acme", logo_url=f"{SAME_ORIGIN}/a.png")
    )
    client = client_with_response("")
    await client.post_payment(payment)
    body = json.loads(client._session.last_body)  # type: ignore[union-attr]
    assert body["brand"] == {"name": "Acme", "logo_url": f"{SAME_ORIGIN}/a.png"}
    assert "child_platform" not in body


async def test_does_not_throw_when_all_logo_fields_are_same_origin_or_absent() -> None:
    client = client_with_response(
        [
            {
                "destinations": DESTINATIONS,
                "platform_logo_url": f"{SAME_ORIGIN}/a.png",
                "platform_logo_light_url": f"{SAME_ORIGIN}/b.png",
                "parent_platform": {"logo_url": f"{SAME_ORIGIN}/c.png", "logo_light_url": f"{SAME_ORIGIN}/d.png"},
                "brand": {"logo_url": f"{SAME_ORIGIN}/e.png"},
            },
            {"destinations": DESTINATIONS},
        ]
    )

    payments = await client.get_payments("value")

    assert len(payments) == 2


async def test_404_returns_an_empty_list() -> None:
    client = client_with_response("", status=404)

    assert await client.get_payments("value") == []


async def test_empty_body_returns_an_empty_list() -> None:
    client = client_with_response("", status=200)

    assert await client.get_payments("value") == []


async def test_server_error_raises_incomplete() -> None:
    client = client_with_response("nope", status=500)

    with pytest.raises(IncompleteError):
        await client.get_payments("value")


async def test_get_payments_passes_30s_timeout() -> None:
    from branta.client import HTTP_TIMEOUT_SECONDS, _HTTP_TIMEOUT

    assert HTTP_TIMEOUT_SECONDS == 30
    client = client_with_response([])
    await client.get_payments("value")
    assert client._session.last_timeout is _HTTP_TIMEOUT  # type: ignore[union-attr]


async def test_get_payments_timeout_is_incomplete() -> None:
    class _TimeoutSession:
        def get(self, url: str, headers: dict | None = None, **kwargs: object) -> object:
            raise TimeoutError("timed out")

    options = BrantaApiOptions(environment=BrantaEnvironment.Localhost, api_key="key")
    client = BrantaClient(default_options=options, session=_TimeoutSession())  # type: ignore[arg-type]
    with pytest.raises(IncompleteError):
        await client.get_payments("value")


def _manifest_version() -> str:
    import re
    from pathlib import Path

    text = (Path(__file__).resolve().parent.parent / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'^version\s*=\s*"([^"]+)"', text, re.MULTILINE)
    assert match is not None
    return match.group(1)


def _payment() -> Payment:
    from branta.models import Destination

    return Payment(destinations=[Destination(value="value")])


async def test_post_payment_sends_sdk_header_with_manifest_version() -> None:
    client = client_with_response("")

    await client.post_payment(_payment())

    session = client._session
    assert session.last_headers["X-Branta-SDK"] == f"python/{_manifest_version()}"  # type: ignore[union-attr]
    assert "X-Branta-SDK" not in str(session.last_body)  # type: ignore[union-attr]


async def test_post_payment_sdk_header_is_not_part_of_hmac_signature_input() -> None:
    session = _FakeSession(_FakeResponse(200, ""))
    options = BrantaApiOptions(environment=BrantaEnvironment.Localhost, api_key="key", hmac_secret="secret")
    client = BrantaClient(default_options=options, session=session)  # type: ignore[arg-type]

    await client.post_payment(_payment())

    import hashlib
    import hmac

    headers = session.last_headers or {}
    message = f"POST|{SAME_ORIGIN}/v2/payments|{session.last_body}|{headers['X-HMAC-Timestamp']}"
    expected = hmac.new(b"secret", message.encode(), hashlib.sha256).hexdigest()
    assert headers["X-HMAC-Signature"] == expected


async def test_get_payments_does_not_send_sdk_header() -> None:
    client = client_with_response([])

    await client.get_payments("value")

    assert "X-Branta-SDK" not in client._session.last_headers  # type: ignore[union-attr]


async def test_is_api_key_valid_does_not_send_sdk_header() -> None:
    client = client_with_response("")

    await client.is_api_key_valid()

    assert "X-Branta-SDK" not in client._session.last_headers  # type: ignore[union-attr]


# ---- API key and environment ------------------------------------------------

HEX = "b" * 64


def _client_for(environment: BrantaEnvironment, api_key: str) -> BrantaClient:
    session = _FakeSession(_FakeResponse(200, ""))
    options = BrantaApiOptions(environment=environment, api_key=api_key)
    return BrantaClient(default_options=options, session=session)  # type: ignore[arg-type]


def _requests_made(client: BrantaClient) -> bool:
    return client._session.last_headers is not None  # type: ignore[union-attr]


async def test_post_payment_staging_key_on_production_raises_with_reason_and_sends_nothing() -> None:
    from branta.exceptions import BrantaPaymentExceptionReason

    client = _client_for(BrantaEnvironment.Production, f"branta_staging_{HEX}")

    with pytest.raises(BrantaPaymentException) as raised:
        await client.post_payment(_payment())

    assert raised.value.reason is BrantaPaymentExceptionReason.ApiKeyWrongEnvironment
    assert raised.value.reason == "api_key_wrong_environment"
    assert "issued for Staging but the SDK is set to Production" in str(raised.value)
    assert not _requests_made(client)


async def test_wrong_environment_message_never_contains_the_key() -> None:
    client = _client_for(BrantaEnvironment.Staging, f"branta_live_{HEX}")

    with pytest.raises(BrantaPaymentException) as raised:
        await client.post_payment(_payment())

    assert HEX not in str(raised.value)


async def test_post_payment_per_call_environment_override_is_checked() -> None:
    client = _client_for(BrantaEnvironment.Production, f"branta_live_{HEX}")

    with pytest.raises(BrantaPaymentException) as raised:
        await client.post_payment(_payment(), BrantaApiOptions(environment=BrantaEnvironment.Staging))

    assert raised.value.reason == "api_key_wrong_environment"
    assert not _requests_made(client)


@pytest.mark.parametrize(
    "environment,api_key",
    [
        (BrantaEnvironment.Production, f"branta_live_{HEX}"),
        (BrantaEnvironment.Staging, f"branta_staging_{HEX}"),
        (BrantaEnvironment.Localhost, f"branta_dev_{HEX}"),
        # Keys issued before prefixes existed carry none, so they pass in every environment.
        (BrantaEnvironment.Production, HEX),
        (BrantaEnvironment.Staging, HEX),
        (BrantaEnvironment.Localhost, "key"),
    ],
)
async def test_post_payment_matching_key_and_key_without_a_prefix_are_sent(
    environment: BrantaEnvironment, api_key: str
) -> None:
    client = _client_for(environment, api_key)

    await client.post_payment(_payment())

    assert client._session.last_headers["Authorization"] == f"Bearer {api_key}"  # type: ignore[union-attr]


async def test_is_api_key_valid_key_for_another_environment_is_false_without_a_request() -> None:
    client = _client_for(BrantaEnvironment.Production, f"branta_staging_{HEX}")

    assert await client.is_api_key_valid() is False
    assert not _requests_made(client)


async def test_is_api_key_valid_matching_key_asks_the_server() -> None:
    client = _client_for(BrantaEnvironment.Production, f"branta_live_{HEX}")

    assert await client.is_api_key_valid() is True
    assert _requests_made(client)


async def test_get_payments_does_not_need_or_check_a_key() -> None:
    client = _client_for(BrantaEnvironment.Production, f"branta_staging_{HEX}")

    assert await client.get_payments("value") == []


def test_payment_exception_reason_defaults_to_none() -> None:
    assert BrantaPaymentException("Unauthorized").reason is None
    assert str(BrantaPaymentException("Unauthorized")) == "Unauthorized"


# ---- timeout_seconds ----------------------------------------------------------


async def test_timeout_seconds_is_used_for_every_call() -> None:
    session = _FakeSession(_FakeResponse(200, ""))
    options = BrantaApiOptions(environment=BrantaEnvironment.Localhost, api_key="key")
    client = BrantaClient(default_options=options, session=session, timeout_seconds=7.5)  # type: ignore[arg-type]

    await client.get_payments("value")
    assert session.last_timeout.total == 7.5  # type: ignore[union-attr]
    await client.post_payment(_payment())
    assert session.last_timeout.total == 7.5  # type: ignore[union-attr]
    await client.is_api_key_valid()
    assert session.last_timeout.total == 7.5  # type: ignore[union-attr]


async def test_default_timeout_is_unchanged_when_timeout_seconds_is_omitted() -> None:
    from branta.client import _HTTP_TIMEOUT

    client = client_with_response([])
    await client.get_payments("value")
    assert client._session.last_timeout is _HTTP_TIMEOUT  # type: ignore[union-attr]


@pytest.mark.parametrize("bad", [0, -1, -0.5, float("nan"), float("inf"), True, False, "5", [5], object()])
def test_timeout_seconds_rejects_anything_but_a_positive_finite_number(bad: object) -> None:
    options = BrantaApiOptions(environment=BrantaEnvironment.Localhost, api_key="key")

    with pytest.raises(ValueError, match="timeout_seconds must be a positive number of seconds"):
        BrantaClient(default_options=options, timeout_seconds=bad)  # type: ignore[arg-type]


@pytest.mark.parametrize("good", [1, 0.001, 30, 120.5])
def test_timeout_seconds_accepts_a_positive_number(good: float) -> None:
    options = BrantaApiOptions(environment=BrantaEnvironment.Localhost, api_key="key")

    BrantaClient(default_options=options, timeout_seconds=good)
