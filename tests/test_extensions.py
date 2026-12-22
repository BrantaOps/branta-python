import pytest

from branta.enums import BrantaEnvironment, DestinationType
from branta.extensions import (
    get_derived_key_type,
    get_url,
    is_ark,
    is_bolt11,
    is_silent_payment,
    is_spark_invoice,
    to_normalized_hash,
    to_url_fragment,
)


class TestGetUrl:
    def test_localhost(self):
        assert get_url(BrantaEnvironment.Localhost) == "http://localhost:3000"

    def test_production(self):
        assert get_url(BrantaEnvironment.Production) == "https://api.branta.pro"

    def test_staging(self):
        assert get_url(BrantaEnvironment.Staging) == "https://api.staging.branta.pro"


class TestIsBolt11:
    def test_lnbc_is_bolt11(self):
        assert is_bolt11("lnbc100n1ptest") is True

    def test_lntb_is_bolt11(self):
        assert is_bolt11("lntb100n1ptest") is True

    def test_lnbcrt_is_bolt11(self):
        assert is_bolt11("lnbcrt100n1ptest") is True

    def test_uppercase_is_bolt11(self):
        assert is_bolt11("LNBC100N1PTEST") is True

    def test_mixed_case_is_bolt11(self):
        assert is_bolt11("LnBc100n1ptest") is True

    def test_bitcoin_address_not_bolt11(self):
        assert is_bolt11("1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa") is False

    def test_empty_string_not_bolt11(self):
        assert is_bolt11("") is False


class TestIsArk:
    def test_ark1_prefix_is_ark(self):
        assert is_ark("ark1testaddress") is True

    def test_uppercase_is_ark(self):
        assert is_ark("ARK1TESTADDRESS") is True

    def test_tark1_prefix_is_ark(self):
        assert is_ark("tark1testaddress") is True
        assert is_ark("TARK1TESTADDRESS") is True

    def test_bitcoin_address_not_ark(self):
        assert is_ark("bc1qtest") is False


class TestIsSilentPayment:
    def test_sp1_is_silent_payment(self):
        assert is_silent_payment("sp1testpayment") is True

    def test_tsp1_is_silent_payment(self):
        assert is_silent_payment("tsp1testpayment") is True

    def test_uppercase_is_silent_payment(self):
        assert is_silent_payment("SP1TESTPAYMENT") is True

    def test_bitcoin_address_not_silent_payment(self):
        assert is_silent_payment("bc1qtest") is False


class TestGetHashZkType:
    def test_bolt11_returns_bolt11_type(self):
        assert get_derived_key_type("lnbc100n1ptest") == DestinationType.Bolt11

    def test_ark_returns_ark_type(self):
        assert get_derived_key_type("ark1testaddress") == DestinationType.ArkAddress
        assert get_derived_key_type("tark1testaddress") == DestinationType.ArkAddress

    def test_silent_payment_returns_silent_payment_type(self):
        assert get_derived_key_type("sp1testpayment") == DestinationType.SilentPayment

    def test_spark_invoice_returns_spark_invoice_type(self):
        invoice = f"spark1p{'q' * 150}"
        assert get_derived_key_type(invoice) == DestinationType.SparkInvoice
        assert get_derived_key_type(invoice.upper()) == DestinationType.SparkInvoice

    def test_spark_address_returns_none(self):
        assert get_derived_key_type("spark1pgssyuuuhnrrdjswal5c3s3rafw9w3y5dd4cjy3duxlf7hjzkp0rqx6dj6mrhu") is None

    def test_bitcoin_address_returns_none(self):
        assert get_derived_key_type("1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa") is None

    def test_random_string_returns_none(self):
        assert get_derived_key_type("random-string") is None


class TestIsSparkInvoice:
    @pytest.mark.parametrize("prefix", ["spark1", "sparkrt1", "sparkt1", "sparks1", "sparkl1"])
    def test_accepts_all_five_network_prefixes(self, prefix):
        assert is_spark_invoice(prefix + "q" * 120) is True

    def test_needs_more_than_100_characters(self):
        assert is_spark_invoice("spark1" + "q" * 94) is False
        assert is_spark_invoice("spark1" + "q" * 95) is True

    def test_rejects_characters_outside_bech32_and_unlisted_prefixes(self):
        assert is_spark_invoice("spark1" + "q" * 120 + "b") is False
        assert is_spark_invoice("sparkx1" + "q" * 120) is False
        assert is_spark_invoice("spark" + "q" * 120) is False
        assert is_spark_invoice("") is False

    def test_unicode_lookalike_is_not_an_invoice(self):
        # re.ASCII, matching the JS case-insensitive check: U+017F is not a Bech32 "s".
        assert is_spark_invoice("\u017fpark1" + "q" * 120) is False


class TestToNormalizedHash:
    def test_fixed_vector_matches_every_sdk(self):
        assert to_normalized_hash("test") == "9F86D081884C7D659A2FEAA0C55AD015A3BF4F1B2B0B822CD15D6C15B0F00A08"
        assert to_normalized_hash("TEST") == "9F86D081884C7D659A2FEAA0C55AD015A3BF4F1B2B0B822CD15D6C15B0F00A08"
        assert (
            to_normalized_hash("LNBC10U1PTestInvoice")
            == "261D7974DC0541402A222AC17973D3FF412878C1C179FCD4D866094D610B4496"
        )

    def test_produces_uppercase_hex(self):
        result = to_normalized_hash("lnbc100n1ptest")
        assert result == result.upper()
        assert all(c in "0123456789ABCDEF" for c in result)

    def test_lowercase_input_same_as_uppercase(self):
        assert to_normalized_hash("LNBC100N1PTEST") == to_normalized_hash("lnbc100n1ptest")

    def test_produces_64_char_sha256(self):
        result = to_normalized_hash("test-value")
        assert len(result) == 64

    def test_known_value(self):
        import hashlib
        value = "lnbc100n1ptest"
        expected = hashlib.sha256(value.lower().encode()).hexdigest().upper()
        assert to_normalized_hash(value) == expected


class TestToUrlFragment:
    def test_empty_dict_returns_empty_string(self):
        assert to_url_fragment({}) == ""

    def test_single_key_formats_correctly(self):
        result = to_url_fragment({"abc-123": "my-secret"})
        assert result == "#k-abc-123=my-secret"

    def test_multiple_keys_joined_with_ampersand(self):
        result = to_url_fragment({"id1": "key1", "id2": "key2"})
        assert result == "#k-id1=key1&k-id2=key2"

    def test_encodes_reserved_characters_in_id_and_key(self):
        result = to_url_fragment({"AAAA&k-BBBB": "sec ret&=#"})
        assert result == "#k-AAAA%26k-BBBB=sec%20ret%26%3D%23"


class TestApiKeyEnvironment:
    HEX = "a" * 64

    def test_reads_the_prefix(self):
        from branta.extensions import get_api_key_environment

        assert get_api_key_environment(f"branta_live_{self.HEX}") == BrantaEnvironment.Production
        assert get_api_key_environment(f"branta_staging_{self.HEX}") == BrantaEnvironment.Staging
        assert get_api_key_environment(f"branta_dev_{self.HEX}") == BrantaEnvironment.Localhost

    def test_a_key_without_a_known_prefix_is_none(self):
        from branta.extensions import get_api_key_environment

        assert get_api_key_environment(self.HEX) is None
        assert get_api_key_environment(f"branta_other_{self.HEX}") is None
        assert get_api_key_environment("") is None


class TestGetEnvironment:
    def test_override_wins_then_default_then_none(self):
        from branta.extensions import get_environment
        from branta.options import BrantaApiOptions

        default = BrantaApiOptions(environment=BrantaEnvironment.Production)
        override = BrantaApiOptions(environment=BrantaEnvironment.Staging)

        assert get_environment(default, override) == BrantaEnvironment.Staging
        assert get_environment(default, BrantaApiOptions()) == BrantaEnvironment.Production
        assert get_environment(default, None) == BrantaEnvironment.Production
        assert get_environment(None, None) is None
