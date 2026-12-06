from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from urllib.parse import unquote, urlparse

from branta.enums import DestinationType, evm_token_type, solana_token_type, ton_token_type, tron_token_type
from branta.extensions import get_derived_key_type, is_ark, is_bolt11, is_silent_payment, is_spark_invoice

_COLON_TO_QUESTION = re.compile(r"(?<=:)[^?]*")
_MALFORMED_ESCAPE = re.compile(r"%(?![0-9A-Fa-f]{2})")
_ERC681_PATH = re.compile(r"(0x[0-9a-fA-F]{40})@([0-9]+)/transfer")
_EVM_ADDRESS = re.compile(r"0x[0-9a-fA-F]{40}", re.IGNORECASE)
_SOLANA_ADDRESS = re.compile(r"[1-9A-HJ-NP-Za-km-z]{32,44}")
_TRON_ADDRESS = re.compile(r"T[1-9A-HJ-NP-Za-km-z]{33}")
_TON_ADDRESS = re.compile(r"[A-Za-z0-9_-]{48}")
_TON_TRANSFER_PREFIX = "//transfer/"
# Native ETH path: a lowercase 0x, 40 hex digits in any case, and exactly @1. 0X is not bound.
_NATIVE_ETH_PATH = re.compile(r"(0x[0-9a-fA-F]{40})@1")


@dataclass
class QrDestination:
    value: str
    type: Optional[DestinationType] = None
    # True when this address participates in the secret-key swap check.
    secret_key: bool = False


def _normalize_qr_text(qr_text: str) -> str:
    # URL parsers drop tab/LF/CR anywhere and leading/trailing C0 controls before
    # they read the scheme. Typing has to see that same text.
    value = qr_text.strip()
    start = 0
    end = len(value)
    while start < end and ord(value[start]) <= 0x20:
        start += 1
    while end > start and ord(value[end - 1]) <= 0x20:
        end -= 1
    value = value[start:end]
    return value.replace("\t", "").replace("\n", "").replace("\r", "")


def _try_parse_url(text: str):
    try:
        parsed = urlparse(text)
    except ValueError:
        # An unbalanced "[" in the authority, for example. Treat the text as an untyped
        # destination, the same as any other input that is not a URI.
        return None
    if not parsed.scheme or not re.match(r"^[A-Za-z][A-Za-z0-9+.\-]*$", parsed.scheme):
        return None
    return parsed


def _get_destination(text: str) -> Optional[str]:
    match = _COLON_TO_QUESTION.search(text)
    return match.group(0) if match else None


def _starts_with_i(value: str, prefix: str) -> bool:
    return value.lower().startswith(prefix.lower())


def detect_destination_type(value: str) -> Optional[DestinationType]:
    if is_bolt11(value):
        return DestinationType.Bolt11
    if is_ark(value):
        return DestinationType.ArkAddress
    if is_silent_payment(value):
        return DestinationType.SilentPayment
    if is_spark_invoice(value):
        return DestinationType.SparkInvoice
    if (
        value.startswith("1")
        or value.startswith("3")
        or _starts_with_i(value, "bc1")
        or _starts_with_i(value, "tb1")
        or _starts_with_i(value, "bcrt1")
    ):
        return DestinationType.BitcoinAddress
    return None


def _get_destination_type(text: str) -> Optional[DestinationType]:
    if _starts_with_i(text, "bitcoin:"):
        return DestinationType.BitcoinAddress
    if _starts_with_i(text, "lightning:"):
        dest = _get_destination(text)
        if dest and is_bolt11(dest):
            return DestinationType.Bolt11
    return None


def _decode_component(raw: str) -> str:
    if _MALFORMED_ESCAPE.search(raw):
        raise ValueError("malformed escape")
    return unquote(raw)


def _parse_query_string(query: str) -> Dict[str, str]:
    result: Dict[str, str] = {}
    trimmed = query[1:] if query.startswith("?") else query
    if not trimmed:
        return result
    for part in trimmed.split("&"):
        if not part:
            continue
        idx = part.find("=")
        raw_key = part if idx == -1 else part[:idx]
        raw_value = "" if idx == -1 else part[idx + 1 :]
        if not raw_key:
            continue
        try:
            key = _decode_component(raw_key).lower()
            value = _decode_component(raw_value)
        except ValueError:
            continue
        if key not in result:
            result[key] = value
    return result


def _query_from_text(text: str) -> str:
    # A "?" after the "#" belongs to the fragment, not the query.
    hash_idx = text.find("#")
    if hash_idx != -1:
        text = text[:hash_idx]
    q = text.find("?")
    return "" if q == -1 else text[q:]


def _erc681_path(text: str) -> str:
    """Path of an ethereum: URI, without scheme, query, or fragment. One leading slash is dropped."""
    rest = text[text.index(":") + 1 :]
    for delimiter in ("?", "#"):
        cut = rest.find(delimiter)
        if cut != -1:
            rest = rest[:cut]
    return rest[1:] if rest.startswith("/") else rest


def _parse_erc681(text: str) -> Optional[Tuple[DestinationType, str]]:
    """ERC-681 token transfer. Chain id and contract select one destination type.
    The deposit address is the `address` query param."""
    match = _ERC681_PATH.fullmatch(_erc681_path(text))
    if match is None:
        return None
    chain_digits = match.group(2).lstrip("0") or "0"
    if len(chain_digits) > 15:
        # No supported chain id has more than 15 digits. This also keeps int() under
        # Python's limit on digits in a string-to-int conversion.
        return None
    destination_type = evm_token_type(int(chain_digits), match.group(1))
    if destination_type is None:
        return None
    address = _parse_query_string(_query_from_text(text)).get("address")
    if address is None or _EVM_ADDRESS.fullmatch(address) is None:
        return None
    return destination_type, address


def _split_raw(text: str) -> Tuple[str, str]:
    """The raw text split once, the same way in every Branta SDK: after the first ":", cut at the first
    "#", then split at the first "?". Nothing is decoded or normalised, so the shape checks do not depend
    on a URL library. Returns (path, query)."""
    after_scheme = text[text.index(":") + 1 :]
    hash_idx = after_scheme.find("#")
    before_fragment = after_scheme if hash_idx == -1 else after_scheme[:hash_idx]
    question = before_fragment.find("?")
    if question == -1:
        return before_fragment, ""
    return before_fragment[:question], before_fragment[question + 1 :]


def _has_query_key(query: str, key: str) -> bool:
    """True when a raw query has `key`, in any letter case, with any value, even empty or malformed."""
    for part in query.split("&"):
        raw_key = part.split("=", 1)[0]
        try:
            decoded = unquote(raw_key, errors="strict")
        except ValueError:
            # A key that does not decode is compared as written.
            decoded = raw_key
        if decoded.lower() == key:
            return True
    return False


def _parse_native_eth(path: str, query: str) -> Optional[Tuple[DestinationType, str]]:
    """Native ETH, `ethereum:<recipient>@1`. The chain id is part of the type, and there is no contract or
    function. The shape is checked on the raw text, not on URL parts: the path must be exactly
    `<0x address>@1`, so a function (`/transfer`), a leading slash, `;` parameters, an ENS name, a
    percent-encoded character, and any other chain are not bound. An `address` query key is not bound
    either. The recipient is the path, and a wallet might read that key as the recipient."""
    match = _NATIVE_ETH_PATH.fullmatch(path)
    if match is None:
        return None
    if _has_query_key(query, "address"):
        return None
    return DestinationType.EthEthereum, match.group(1)


def _parse_ethereum(text: str) -> Optional[Tuple[DestinationType, str]]:
    """`ethereum:` is either a native transfer or an ERC-681 token transfer. The two are told apart by the
    raw path: a path of exactly `<0x address>@1` is native and is decided there, native or not bound, and
    never reaches the token parser."""
    path, query = _split_raw(text)
    if _NATIVE_ETH_PATH.fullmatch(path) is not None:
        return _parse_native_eth(path, query)
    return _parse_erc681(text)


def _parse_solana_pay(text: str) -> Optional[Tuple[DestinationType, str]]:
    """Solana Pay transfer. The `spl-token` mint selects one destination type.
    The path is the recipient and nothing else: `solana:/<addr>` is not the documented shape."""
    rest = text[text.index(":") + 1 :]
    for delimiter in ("?", "#"):
        cut = rest.find(delimiter)
        if cut != -1:
            rest = rest[:cut]
    if _SOLANA_ADDRESS.fullmatch(rest) is None:
        return None
    mint = _parse_query_string(_query_from_text(text)).get("spl-token")
    if mint is None:
        return None
    destination_type = solana_token_type(mint)
    if destination_type is None:
        return None
    return destination_type, rest


def _parse_tron(text: str) -> Optional[Tuple[DestinationType, str]]:
    """Tron transfer. The `token` contract selects one destination type. A missing or unlisted
    contract is not bound. The path is the recipient and nothing else: `tron:/<addr>` is not the
    documented shape. A missing `token` is a native TRX request."""
    rest = text[text.index(":") + 1 :]
    for delimiter in ("?", "#"):
        cut = rest.find(delimiter)
        if cut != -1:
            rest = rest[:cut]
    if _TRON_ADDRESS.fullmatch(rest) is None:
        return None
    contract = _parse_query_string(_query_from_text(text)).get("token")
    if contract is None:
        return None
    destination_type = tron_token_type(contract)
    if destination_type is None:
        return None
    return destination_type, rest


def _parse_ton(text: str) -> Optional[Tuple[DestinationType, str]]:
    """TON jetton transfer, `ton://transfer/<recipient>?jetton=<master>`. The `jetton` master selects
    one destination type. A missing or unlisted master is not bound: a missing `jetton` is a native
    Toncoin transfer. `transfer` is the host and must be lowercase, and the recipient is the whole path:
    a 48-character base64url address, matched as the exact string. The shape is checked on the raw text
    because URL libraries differ on the host of a non-special scheme."""
    path, _ = _split_raw(text)
    if not path.startswith(_TON_TRANSFER_PREFIX):
        return None
    rest = path[len(_TON_TRANSFER_PREFIX) :]
    if _TON_ADDRESS.fullmatch(rest) is None:
        return None
    master = _parse_query_string(_query_from_text(text)).get("jetton")
    if master is None:
        return None
    destination_type = ton_token_type(master)
    if destination_type is None:
        return None
    return destination_type, rest


class QRParser:
    def __init__(self, qr_text: str) -> None:
        self.destinations: list[QrDestination] = []
        # branta_id / branta_secret from a bitcoin:, native ETH or ERC-681 ethereum:, Solana Pay solana:, tron:, or ton://transfer URI (legacy "on_chain" names).
        self.on_chain_encryption_text: Optional[str] = None
        self.on_chain_encryption_secret: Optional[str] = None
        self.has_unverifiable_instruction = False
        # Destination types this scan may decrypt.
        # Native ETH sets eth_ethereum. ERC-681 sets one type from the chain id and token contract. Solana Pay sets one type from
        # the spl-token mint. tron: sets one type from the token contract. ton://transfer sets one type from
        # the jetton master. Bitcoin sets bitcoin_address.
        # Empty when the QR has no secret-key instruction.
        self.expected_secret_key_types: List[DestinationType] = []

        text = _normalize_qr_text(qr_text)
        uri = _try_parse_url(text)
        if uri is None:
            self.destinations.append(QrDestination(value=text, type=detect_destination_type(text)))
            return

        scheme = uri.scheme.lower()
        if scheme in ("ethereum", "solana", "tron", "ton"):
            if scheme == "ethereum":
                transfer = _parse_ethereum(text)
            elif scheme == "solana":
                transfer = _parse_solana_pay(text)
            elif scheme == "tron":
                transfer = _parse_tron(text)
            else:
                transfer = _parse_ton(text)
            if transfer is None:
                # Not a transfer this SDK can bind. Keep the raw text so it is unknown.
                self.destinations.append(QrDestination(value=text))
                return
            destination_type, address = transfer
            self.destinations.append(QrDestination(value=address, type=destination_type, secret_key=True))
            self.expected_secret_key_types = [destination_type]
            query_params = _parse_query_string(_query_from_text(text))
            if "branta_id" in query_params:
                self.on_chain_encryption_text = query_params["branta_id"]
            if "branta_secret" in query_params:
                self.on_chain_encryption_secret = query_params["branta_secret"]
            return

        if scheme in ("bitcoin", "lightning"):
            dest = _get_destination(text)
            if dest is not None:
                dest_type = _get_destination_type(text)
                self.destinations.append(
                    QrDestination(
                        value=dest,
                        type=dest_type,
                        secret_key=dest_type == DestinationType.BitcoinAddress,
                    )
                )
                if dest != "" and dest_type != DestinationType.BitcoinAddress and get_derived_key_type(dest) is None:
                    self.has_unverifiable_instruction = True

            query_params = _parse_query_string(_query_from_text(text))

            if "branta_id" in query_params:
                self.on_chain_encryption_text = query_params["branta_id"]
            if "branta_secret" in query_params:
                self.on_chain_encryption_secret = query_params["branta_secret"]

            def add_bindable(key: str, on_chain: bool) -> None:
                if key not in query_params:
                    return
                value = query_params[key]
                dest_type = DestinationType.BitcoinAddress if on_chain else detect_destination_type(value)
                if value != "" and not on_chain and get_derived_key_type(value) is None:
                    self.has_unverifiable_instruction = True
                    return
                self.destinations.append(QrDestination(value=value, type=dest_type, secret_key=on_chain))

            add_bindable("lightning", False)
            add_bindable("ark", False)
            add_bindable("silent_payment", False)
            add_bindable("bc", True)
            add_bindable("tb", True)
            add_bindable("sp", False)
            if "bolt12" in query_params:
                self.has_unverifiable_instruction = True
            if "lno" in query_params:
                self.has_unverifiable_instruction = True
            if "pay" in query_params:
                self.has_unverifiable_instruction = True

            if any(d.secret_key for d in self.destinations):
                self.expected_secret_key_types = [DestinationType.BitcoinAddress]
            return

        self.destinations.append(QrDestination(value=text))

    @property
    def destination(self) -> Optional[str]:
        return self.destinations[0].value if self.destinations else None

    @property
    def destination_type(self) -> Optional[DestinationType]:
        return self.destinations[0].type if self.destinations else None

    def has_branta_params(self) -> bool:
        return self.on_chain_encryption_text is not None and self.on_chain_encryption_secret is not None
