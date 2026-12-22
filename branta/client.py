from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import math
import time
from importlib.metadata import PackageNotFoundError, version as _package_version
from typing import List, Optional
from urllib.parse import quote, urlparse

import aiohttp

from branta.exceptions import BrantaPaymentException, BrantaPaymentExceptionReason, IncompleteError
from branta.extensions import (
    get_api_key,
    get_api_key_environment,
    get_base_url,
    get_environment,
    get_hmac_secret,
)
from branta.models import Payment
from branta.options import BrantaApiOptions
from branta.serialization import payment_from_api, payment_to_api

_STATUS_TEXT = {
    400: "BadRequest",
    401: "Unauthorized",
    403: "Forbidden",
    404: "NotFound",
    409: "Conflict",
    422: "UnprocessableEntity",
    429: "TooManyRequests",
    500: "InternalServerError",
    502: "BadGateway",
    503: "ServiceUnavailable",
    504: "GatewayTimeout",
}

# Default wall-clock timeout for every HTTP call (GET, POST, health-check).
HTTP_TIMEOUT_SECONDS = 30
_HTTP_TIMEOUT = aiohttp.ClientTimeout(total=HTTP_TIMEOUT_SECONDS)


def validate_timeout_seconds(timeout_seconds: Optional[float]) -> Optional[float]:
    """A positive, finite number of seconds, or None for the 30 second default."""
    if timeout_seconds is None:
        return None
    if (
        isinstance(timeout_seconds, bool)
        or not isinstance(timeout_seconds, (int, float))
        or not math.isfinite(timeout_seconds)
        or timeout_seconds <= 0
    ):
        raise ValueError("Branta: timeout_seconds must be a positive number of seconds.")
    return timeout_seconds


def _sdk_header_value() -> Optional[str]:
    # Version comes from the installed package metadata (pyproject.toml), so it cannot drift.
    try:
        return f"python/{_package_version('branta')}"
    except PackageNotFoundError:
        return None


_SDK_HEADER_VALUE = _sdk_header_value()


def _hmac_sha256_hex(secret: str, message: str) -> str:
    return hmac.new(secret.encode("utf-8"), message.encode("utf-8"), hashlib.sha256).hexdigest()


def _encode_uri_component(value: str) -> str:
    return quote(value, safe="-_.!~*'()")


class BrantaClient:
    def __init__(
        self,
        default_options: Optional[BrantaApiOptions] = None,
        session: Optional[aiohttp.ClientSession] = None,
        *,
        integration_metrics_token: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
    ) -> None:
        validated = validate_timeout_seconds(timeout_seconds)
        self._default_options = default_options
        self._session = session
        self._integration_metrics_token = integration_metrics_token
        self._timeout = _HTTP_TIMEOUT if validated is None else aiohttp.ClientTimeout(total=validated)

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None:
            self._session = aiohttp.ClientSession(timeout=self._timeout)
        return self._session

    async def get_payments(
        self,
        destination_value: str,
        options: Optional[BrantaApiOptions] = None,
    ) -> List[Payment]:
        base_url = get_base_url(self._default_options, options)
        headers = self._build_headers(options, require_api_key=False)
        url = f"{base_url}/v2/payments/{_encode_uri_component(destination_value)}"

        session = await self._get_session()
        try:
            async with session.get(url, headers=headers, timeout=self._timeout) as response:
                if response.status == 404:
                    return []
                if not response.ok:
                    raise IncompleteError(_STATUS_TEXT.get(response.status, str(response.status)))
                text = await response.text()
                if len(text) == 0:
                    return []
                parsed = json.loads(text)
                raw_list = parsed if isinstance(parsed, list) else []
                payments = [payment_from_api(item) for item in raw_list]
                self._verify_logo_urls(base_url, payments)
                return payments
        except (BrantaPaymentException, IncompleteError, asyncio.CancelledError):
            raise
        except Exception as exc:
            raise IncompleteError(str(exc)) from exc

    async def post_payment(
        self,
        payment: Payment,
        options: Optional[BrantaApiOptions] = None,
    ) -> Optional[Payment]:
        base_url = get_base_url(self._default_options, options)
        headers = self._build_headers(options, require_api_key=True)
        headers["Content-Type"] = "application/json"
        if _SDK_HEADER_VALUE is not None:
            headers["X-Branta-SDK"] = _SDK_HEADER_VALUE
        body = json.dumps(payment_to_api(payment), separators=(",", ":"))

        self._apply_hmac_headers(headers, base_url, body, options)

        session = await self._get_session()
        async with session.post(
            f"{base_url}/v2/payments", headers=headers, data=body, timeout=self._timeout
        ) as response:
            if not response.ok:
                raise BrantaPaymentException(_STATUS_TEXT.get(response.status, str(response.status)))
            text = await response.text()
            if not text:
                return None
            return payment_from_api(json.loads(text))

    async def is_api_key_valid(
        self,
        options: Optional[BrantaApiOptions] = None,
    ) -> bool:
        base_url = get_base_url(self._default_options, options)
        # A key issued for another environment is not valid here. Skip the request.
        if self._wrong_environment_message(options) is not None:
            return False
        headers = self._build_headers(options, require_api_key=True)

        session = await self._get_session()
        async with session.get(
            f"{base_url}/v2/api-keys/health-check", headers=headers, timeout=self._timeout
        ) as response:
            return response.ok

    def _wrong_environment_message(self, options: Optional[BrantaApiOptions]) -> Optional[str]:
        """Why the API key cannot be used in the configured environment, or None if it can (or there is no key)."""
        api_key = get_api_key(self._default_options, options)
        environment = get_environment(self._default_options, options)
        if api_key is None or environment is None:
            return None
        key_environment = get_api_key_environment(api_key)
        if key_environment is None or key_environment == environment:
            return None
        return (
            f"This API key was issued for {key_environment.value} but the SDK is set to {environment.value}. "
            f"Use a {environment.value} key, or change the environment."
        )

    def _build_headers(self, options: Optional[BrantaApiOptions], require_api_key: bool) -> dict:
        headers: dict = {}
        if require_api_key:
            api_key = get_api_key(self._default_options, options)
            if api_key is None:
                raise BrantaPaymentException("Unauthorized")
            wrong_environment = self._wrong_environment_message(options)
            if wrong_environment is not None:
                raise BrantaPaymentException(
                    wrong_environment, BrantaPaymentExceptionReason.ApiKeyWrongEnvironment
                )
            headers["Authorization"] = f"Bearer {api_key}"
        if self._integration_metrics_token:
            headers["X-Branta-Integration-Token"] = self._integration_metrics_token
        return headers

    def _apply_hmac_headers(
        self,
        headers: dict,
        base_url: str,
        body: str,
        options: Optional[BrantaApiOptions],
    ) -> None:
        hmac_secret = get_hmac_secret(self._default_options, options)
        if hmac_secret is None:
            return
        timestamp = str(int(time.time()))
        trimmed_base = base_url.rstrip("/")
        message = f"POST|{trimmed_base}/v2/payments|{body}|{timestamp}"
        signature = _hmac_sha256_hex(hmac_secret, message)
        headers["X-HMAC-Signature"] = signature
        headers["X-HMAC-Timestamp"] = timestamp

    def _verify_logo_urls(self, base_url: str, payments: List[Payment]) -> None:
        try:
            parsed = urlparse(base_url)
            base_origin = f"{parsed.scheme}://{parsed.netloc}"
        except Exception:
            return

        def check(logo_url: Optional[str], field_name: str) -> None:
            if not logo_url:
                return
            try:
                logo = urlparse(logo_url)
                logo_origin = f"{logo.scheme}://{logo.netloc}"
            except Exception as exc:
                raise BrantaPaymentException(
                    f"{field_name} domain does not match the configured API domain"
                ) from exc
            if logo_origin != base_origin:
                raise BrantaPaymentException(f"{field_name} domain does not match the configured API domain")

        for payment in payments:
            check(payment.platform_logo_url, "platform_logo_url")
            check(payment.platform_logo_light_url, "platform_logo_light_url")
            check(payment.parent_platform.logo_url if payment.parent_platform else None, "parent_platform.logo_url")
            check(
                payment.parent_platform.logo_light_url if payment.parent_platform else None,
                "parent_platform.logo_light_url",
            )
            check(payment.brand.logo_url if payment.brand else None, "brand.logo_url")
            check(payment.brand.logo_light_url if payment.brand else None, "brand.logo_light_url")
