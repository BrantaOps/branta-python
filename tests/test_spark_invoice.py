"""spark_invoice: derived-key ciphertext, add_payment, and verify.

The crypto vectors are shared by every Branta SDK. They pin the derived key and the deterministic ciphertext.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from branta.encryption import AesEncryption
from branta.enums import BrantaEnvironment, DestinationType, VerifyStatus
from branta.exceptions import BrantaPaymentException
from branta.extensions import to_normalized_hash
from branta.models import Destination, Payment
from branta.options import BrantaApiOptions
from branta.service import BrantaService

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "spark-invoices.json").read_text("utf-8"))
CRYPTO_VECTORS = FIXTURE["crypto"]
WITH_AMOUNT = CRYPTO_VECTORS[0]["invoice"]
NO_AMOUNT = CRYPTO_VECTORS[1]["invoice"]
SPARK_ADDRESS = "spark1pgssyuuuhnrrdjswal5c3s3rafw9w3y5dd4cjy3duxlf7hjzkp0rqx6dj6mrhu"

ADDRESS = "bc1qmerchant"
SECRET = "branta-secret"
LOOKUP = "lookup-token"


class FakeClient:
    def __init__(self) -> None:
        self.gets: list[str] = []
        self.posts: list[Payment] = []
        self.stored: dict[str, Payment] = {}

    async def get_payments(self, destination_value: str, options=None):
        del options
        self.gets.append(destination_value)
        payment = self.stored.get(destination_value)
        return [] if payment is None else [copy.deepcopy(payment)]

    async def post_payment(self, payment: Payment, options=None):
        del options
        self.posts.append(copy.deepcopy(payment))
        for destination in payment.destinations:
            self.stored[destination.value] = copy.deepcopy(payment)
        return payment

    async def is_api_key_valid(self, options=None) -> bool:
        del options
        return True


def service(client: FakeClient) -> BrantaService:
    return BrantaService(
        BrantaApiOptions(environment=BrantaEnvironment.Localhost, api_key="key"),
        client=client,  # type: ignore[arg-type]
    )


class TestSparkInvoiceCrypto:
    def test_fixture_lists_both_crypto_vectors(self):
        assert len(CRYPTO_VECTORS) == 2

    @pytest.mark.parametrize("vector", CRYPTO_VECTORS, ids=lambda vector: vector["name"])
    async def test_derived_key_matches_every_sdk(self, vector):
        lowered = vector["invoice"].lower()

        assert to_normalized_hash(vector["invoice"]) == vector["secret"]
        assert await AesEncryption.encrypt(lowered, vector["secret"], True) == vector["lookupValue"]
        assert await AesEncryption.decrypt(vector["lookupValue"], vector["secret"]) == lowered
        # The same ciphertext whatever case the invoice was scanned in.
        assert to_normalized_hash(vector["invoice"].upper()) == vector["secret"]


class TestSparkInvoiceAddPayment:
    async def test_posts_the_derived_key_ciphertext_and_no_plaintext(self):
        client = FakeClient()
        branta = service(client)
        payment = (
            branta.create_payment_builder()
            .add_destination(WITH_AMOUNT, DestinationType.SparkInvoice)
            .set_ttl(3600)
            .build()
        )

        await branta.add_payment(payment)

        assert len(client.posts) == 1
        posted = client.posts[0].destinations[0]
        assert posted.type == DestinationType.SparkInvoice
        assert posted.value == CRYPTO_VECTORS[0]["lookupValue"]
        assert WITH_AMOUNT not in posted.value
        assert WITH_AMOUNT[:40] not in posted.value
        # The caller's Payment is unchanged, so a failed post can be retried.
        assert payment.destinations[0].value == WITH_AMOUNT

    async def test_without_a_type_is_detected_and_encrypted_the_same_way(self):
        client = FakeClient()
        branta = service(client)
        payment = branta.create_payment_builder().add_destination(NO_AMOUNT).build()

        await branta.add_payment(payment)

        posted = client.posts[0].destinations[0]
        assert posted.type == DestinationType.SparkInvoice
        assert posted.value == CRYPTO_VECTORS[1]["lookupValue"]

    async def test_spark_address_throws_because_it_is_not_an_invoice(self):
        client = FakeClient()
        branta = service(client)
        payment = (
            branta.create_payment_builder()
            .add_destination(SPARK_ADDRESS, DestinationType.SparkInvoice)
            .build()
        )

        with pytest.raises(BrantaPaymentException, match="destination type 'spark_invoice' cannot be encrypted"):
            await branta.add_payment(payment)
        assert client.posts == []
        assert payment.destinations[0].value == SPARK_ADDRESS


class TestSparkInvoiceVerify:
    @pytest.mark.parametrize(
        "shape",
        [lambda invoice: invoice, lambda invoice: invoice.upper()],
        ids=["as scanned", "uppercase (QR alphanumeric mode)"],
    )
    async def test_posted_invoice_is_a_match(self, shape):
        client = FakeClient()
        branta = service(client)
        await branta.add_payment(
            branta.create_payment_builder().add_destination(WITH_AMOUNT, DestinationType.SparkInvoice).build()
        )

        result = await branta.verify(shape(WITH_AMOUNT))

        assert result.status == VerifyStatus.Match
        assert result.matched_destinations is not None
        assert len(result.matched_destinations) == 1
        assert result.matched_destinations[0].type == DestinationType.SparkInvoice
        assert result.matched_destinations[0].value == WITH_AMOUNT.lower()

    async def test_a_different_invoice_is_unknown(self):
        client = FakeClient()
        branta = service(client)
        await branta.add_payment(
            branta.create_payment_builder().add_destination(WITH_AMOUNT, DestinationType.SparkInvoice).build()
        )

        # Same address and fields, so the invoice differs only in its last character.
        altered = WITH_AMOUNT[:-1] + ("w" if WITH_AMOUNT.endswith("v") else "v")
        result = await branta.verify(altered)

        assert result.status == VerifyStatus.Unknown
        assert result.payments is None

    async def test_spark_address_is_unknown_without_a_lookup(self):
        client = FakeClient()
        result = await service(client).verify(SPARK_ADDRESS)

        assert result.status == VerifyStatus.Unknown
        assert result.payments is None
        assert client.gets == []

    async def test_spark_uri_is_unknown_without_a_lookup(self):
        client = FakeClient()
        branta = service(client)
        await branta.add_payment(
            branta.create_payment_builder().add_destination(WITH_AMOUNT, DestinationType.SparkInvoice).build()
        )
        client.gets.clear()

        result = await branta.verify(f"spark:{WITH_AMOUNT}")

        assert result.status == VerifyStatus.Unknown
        assert result.payments is None
        assert client.gets == []

    async def test_at_or_under_100_characters_is_unknown_without_a_lookup(self):
        client = FakeClient()
        result = await service(client).verify("spark1" + "q" * 94)

        assert result.status == VerifyStatus.Unknown
        assert client.gets == []

    async def test_hit_with_no_decrypting_spark_invoice_is_unknown(self):
        lookup = CRYPTO_VECTORS[0]["lookupValue"]
        client = FakeClient()
        client.stored[lookup] = Payment(
            destinations=[Destination(value="copied-lookup", type=DestinationType.Bolt11, id="bolt")]
        )

        result = await service(client).verify(WITH_AMOUNT)

        assert result.status == VerifyStatus.Unknown
        assert result.payments is None
        assert client.gets == [lookup]

    async def test_spark_invoice_that_does_not_decrypt_is_unknown(self):
        lookup = CRYPTO_VECTORS[0]["lookupValue"]
        client = FakeClient()
        client.stored[lookup] = Payment(
            destinations=[Destination(value="not-ciphertext", type=DestinationType.SparkInvoice, id="spark")]
        )

        result = await service(client).verify(WITH_AMOUNT)

        assert result.status == VerifyStatus.Unknown
        assert result.payments is None

    async def test_lightning_scheme_looks_the_invoice_up_by_value_format(self):
        client = FakeClient()
        branta = service(client)
        await branta.add_payment(
            branta.create_payment_builder().add_destination(WITH_AMOUNT, DestinationType.SparkInvoice).build()
        )

        result = await branta.verify(f"lightning:{WITH_AMOUNT}")

        assert result.status == VerifyStatus.Match
        assert result.matched_destinations is not None
        assert [destination.type for destination in result.matched_destinations] == [DestinationType.SparkInvoice]
        assert result.matched_destinations[0].value == WITH_AMOUNT.lower()

    @pytest.mark.parametrize("param", ["lightning", "ark", "silent_payment", "sp"])
    async def test_bip21_param_looks_the_invoice_up_by_value_format(self, param):
        address_cipher = await AesEncryption.encrypt(ADDRESS, SECRET)
        client = FakeClient()
        client.stored[LOOKUP] = Payment(
            destinations=[
                Destination(value=address_cipher, type=DestinationType.BitcoinAddress, id="btc-1"),
                Destination(
                    value=CRYPTO_VECTORS[0]["lookupValue"],
                    type=DestinationType.SparkInvoice,
                    id="spark-1",
                ),
            ]
        )

        result = await service(client).verify(
            f"bitcoin:{ADDRESS}?{param}={WITH_AMOUNT}&branta_id={LOOKUP}&branta_secret={SECRET}"
        )

        assert result.status == VerifyStatus.Match
        assert result.matched_destinations is not None
        assert [destination.type for destination in result.matched_destinations] == [
            DestinationType.BitcoinAddress,
            DestinationType.SparkInvoice,
        ]
        assert result.matched_destinations[1].value == WITH_AMOUNT.lower()

    async def test_spark_param_on_a_bitcoin_uri_is_not_bound(self):
        address_cipher = await AesEncryption.encrypt(ADDRESS, SECRET)
        client = FakeClient()
        client.stored[LOOKUP] = Payment(
            destinations=[Destination(value=address_cipher, type=DestinationType.BitcoinAddress, id="btc-1")]
        )

        result = await service(client).verify(
            f"bitcoin:{ADDRESS}?spark={WITH_AMOUNT}&branta_id={LOOKUP}&branta_secret={SECRET}"
        )

        assert result.status == VerifyStatus.Match
        assert result.matched_destinations is not None
        assert [destination.type for destination in result.matched_destinations] == [DestinationType.BitcoinAddress]

    async def test_bitcoin_uri_with_only_a_spark_param_is_unknown_without_a_lookup(self):
        client = FakeClient()
        result = await service(client).verify(f"bitcoin:?spark={WITH_AMOUNT}")

        assert result.status == VerifyStatus.Unknown
        assert result.payments is None
        assert client.gets == []
