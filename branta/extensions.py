from __future__ import annotations

import re
from typing import TYPE_CHECKING, Dict, Optional
from urllib.parse import quote

from branta.enums import BrantaEnvironment, BrantaEnvironmentUrls, DestinationType

if TYPE_CHECKING:
    from branta.options import BrantaApiOptions


def get_url(environment: BrantaEnvironment) -> str:
    try:
        return BrantaEnvironmentUrls[environment]
    except KeyError as exc:
        raise ValueError(f"No URL defined for {environment}") from exc


def get_environment(
    default_options: Optional["BrantaApiOptions"],
    override_options: Optional["BrantaApiOptions"],
) -> Optional[BrantaEnvironment]:
    if override_options is not None and override_options.environment is not None:
        return override_options.environment
    if default_options is not None and default_options.environment is not None:
        return default_options.environment
    return None


def get_base_url(
    default_options: Optional["BrantaApiOptions"],
    override_options: Optional["BrantaApiOptions"],
) -> str:
    environment = get_environment(default_options, override_options)
    if environment is None:
        raise ValueError("Branta: environment is a required option.")
    return get_url(environment)


def get_api_key(
    default_options: Optional["BrantaApiOptions"],
    override_options: Optional["BrantaApiOptions"],
) -> Optional[str]:
    if override_options is not None and override_options.api_key is not None:
        return override_options.api_key
    if default_options is not None and default_options.api_key is not None:
        return default_options.api_key
    return None


# Keys are issued as <prefix><64 hex>. The prefix names the environment that issued the key. Keys issued before
# prefixes existed have none, and are not checked.
_API_KEY_PREFIXES = (
    ("branta_live_", BrantaEnvironment.Production),
    ("branta_staging_", BrantaEnvironment.Staging),
    ("branta_dev_", BrantaEnvironment.Localhost),
)


def get_api_key_environment(api_key: str) -> Optional[BrantaEnvironment]:
    """The environment a key was issued for, or None for a key with no recognized prefix."""
    for prefix, environment in _API_KEY_PREFIXES:
        if api_key.startswith(prefix):
            return environment
    return None


def get_hmac_secret(
    default_options: Optional["BrantaApiOptions"],
    override_options: Optional["BrantaApiOptions"],
) -> Optional[str]:
    if override_options is not None and override_options.hmac_secret is not None:
        return override_options.hmac_secret
    if default_options is not None and default_options.hmac_secret is not None:
        return default_options.hmac_secret
    return None


def is_bolt11(value: str) -> bool:
    lower = value.lower()
    return lower.startswith("lnbc") or lower.startswith("lntb") or lower.startswith("lnbcrt")


def is_ark(value: str) -> bool:
    lower = value.lower()
    return lower.startswith("ark1") or lower.startswith("tark1")


def is_silent_payment(value: str) -> bool:
    lower = value.lower()
    return lower.startswith("sp1") or lower.startswith("tsp1")


# One of the five Spark network prefixes, then only Bech32 characters. Letter case is ignored, and only ASCII
# letters match (re.ASCII), so a look-alike such as U+017F is not a Bech32 "s". Checksum and signature are the
# wallet's job, so they are not checked here.
_SPARK_INVOICE = re.compile(r"spark(?:rt|t|s|l)?1[qpzry9x8gf2tvdw0s3jn54khce6mua7l]+", re.IGNORECASE | re.ASCII)

# A Spark address is 68 to 70 characters and has no signature. The shortest signed invoice is well over 150.
_SPARK_INVOICE_MIN_LENGTH = 101


def is_spark_invoice(value: str) -> bool:
    """A signed Spark invoice (sats or a Spark token). A Spark address, which is only an identity key, is not one."""
    return len(value) >= _SPARK_INVOICE_MIN_LENGTH and _SPARK_INVOICE.fullmatch(value) is not None


def get_derived_key_type(value: str) -> Optional[DestinationType]:
    """bolt11, Ark, silent payments, and Spark invoices encrypt with a key derived from the value."""
    if is_bolt11(value):
        return DestinationType.Bolt11
    if is_ark(value):
        return DestinationType.ArkAddress
    if is_silent_payment(value):
        return DestinationType.SilentPayment
    if is_spark_invoice(value):
        return DestinationType.SparkInvoice
    return None


def to_normalized_hash(value: str) -> str:
    import hashlib

    normalized = value.lower()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest().upper()


# Same reserved-character set as encodeURIComponent. UUIDs and hex hashes are unchanged.
_FRAGMENT_SAFE = "-_.!~*'()"


def _encode_fragment_component(value: str) -> str:
    return quote(value, safe=_FRAGMENT_SAFE)


def to_url_fragment(keys: Dict[str, str]) -> str:
    if not keys:
        return ""
    fragments = [
        f"k-{_encode_fragment_component(key)}={_encode_fragment_component(secret)}"
        for key, secret in keys.items()
    ]
    return "#" + "&".join(fragments)
