import json
from pathlib import Path

import pytest

from branta.enums import EVM_TOKEN_RAILS, SOLANA_TOKEN_RAILS, TON_TOKEN_RAILS, TRON_TOKEN_RAILS, DestinationType
from branta.parser import QRParser


class TestQRParserPlainText:
    def test_bitcoin_address_detected(self):
        parser = QRParser("1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa")
        assert parser.destination == "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa"
        assert parser.destination_type == DestinationType.BitcoinAddress

    def test_bech32_bitcoin_address_detected(self):
        parser = QRParser("bc1qtest")
        assert parser.destination_type == DestinationType.BitcoinAddress

    def test_bolt11_detected(self):
        parser = QRParser("lnbc100n1ptest")
        assert parser.destination_type == DestinationType.Bolt11

    def test_bolt12_is_not_a_destination_type(self):
        parser = QRParser("lnotest")
        assert parser.destination_type is None

    def test_lnurl_is_not_a_destination_type(self):
        parser = QRParser("LNURLtestvalue")
        assert parser.destination_type is None

    def test_ark_address_detected(self):
        parser = QRParser("ark1testaddress")
        assert parser.destination_type == DestinationType.ArkAddress

    def test_signet_ark_address_detected(self):
        parser = QRParser("tark1testaddress")
        assert parser.destination_type == DestinationType.ArkAddress

    def test_silent_payment_detected(self):
        parser = QRParser("sp1testpayment")
        assert parser.destination_type == DestinationType.SilentPayment

    def test_tsp1_silent_payment_detected(self):
        parser = QRParser("tsp1testpayment")
        assert parser.destination_type == DestinationType.SilentPayment

    def test_ln_address_is_not_a_destination_type(self):
        parser = QRParser("user@domain.com")
        assert parser.destination_type is None

    def test_ethereum_address_is_not_a_destination_type(self):
        parser = QRParser("0x" + "a" * 40)
        assert parser.destination_type is None

    def test_tron_address_is_not_a_destination_type(self):
        parser = QRParser("T" + "a" * 33)
        assert parser.destination_type is None

    def test_whitespace_trimmed(self):
        parser = QRParser("  bc1qtest  ")
        assert parser.destination == "bc1qtest"


class TestQRParserBitcoinURI:
    def test_bitcoin_uri_extracts_address(self):
        parser = QRParser("bitcoin:bc1qtest")
        assert parser.destination == "bc1qtest"
        assert parser.destination_type == DestinationType.BitcoinAddress

    def test_bitcoin_uri_with_query_params_extracts_address(self):
        parser = QRParser("bitcoin:bc1qtest?amount=0.001")
        assert parser.destination == "bc1qtest"

    def test_bitcoin_uri_with_lightning_param(self):
        parser = QRParser("bitcoin:bc1qtest?lightning=lnbc100n1ptest")
        assert len(parser.destinations) == 2
        assert parser.destinations[0].value == "bc1qtest"
        assert parser.destinations[1].value == "lnbc100n1ptest"
        assert parser.destinations[1].type == DestinationType.Bolt11

    def test_bitcoin_uri_with_bolt12_param(self):
        parser = QRParser("bitcoin:bc1qtest?bolt12=lnotest")
        assert [d.value for d in parser.destinations] == ["bc1qtest"]
        assert parser.has_unverifiable_instruction is True

    def test_bitcoin_uri_with_ark_param(self):
        parser = QRParser("bitcoin:bc1qtest?ark=ark1testaddress")
        assert parser.destinations[1].value == "ark1testaddress"
        assert parser.destinations[1].type == DestinationType.ArkAddress

    def test_bitcoin_uri_with_silent_payment_param(self):
        parser = QRParser("bitcoin:bc1qtest?silent_payment=sp1testpayment")
        assert parser.destinations[1].value == "sp1testpayment"
        assert parser.destinations[1].type == DestinationType.SilentPayment

    def test_bitcoin_uri_with_branta_params(self):
        parser = QRParser("bitcoin:bc1qtest?branta_id=enc-id&branta_secret=my-secret")
        assert parser.on_chain_encryption_text == "enc-id"
        assert parser.on_chain_encryption_secret == "my-secret"

    def test_has_branta_params_true_when_both_params_present(self):
        parser = QRParser("bitcoin:bc1qtest?branta_id=enc-id&branta_secret=my-secret")
        assert parser.has_branta_params() is True

    def test_has_branta_params_false_when_missing_secret(self):
        parser = QRParser("bitcoin:bc1qtest?branta_id=enc-id")
        assert parser.has_branta_params() is False

    def test_has_branta_params_false_for_plain_address(self):
        parser = QRParser("bitcoin:bc1qtest")
        assert parser.has_branta_params() is False

    def test_url_encoded_branta_params_decoded(self):
        parser = QRParser("bitcoin:bc1qtest?branta_id=enc%2Bid&branta_secret=my%20secret")
        assert parser.on_chain_encryption_text == "enc+id"
        assert parser.on_chain_encryption_secret == "my secret"


class TestQRParserLightningURI:
    def test_lightning_bolt11_uri(self):
        parser = QRParser("lightning:lnbc100n1ptest")
        assert parser.destination == "lnbc100n1ptest"
        assert parser.destination_type == DestinationType.Bolt11

    def test_lightning_uri_uppercase(self):
        parser = QRParser("LIGHTNING:LNBC100N1PTEST")
        assert parser.destination_type == DestinationType.Bolt11

    def test_lightning_bolt12_uri(self):
        parser = QRParser("lightning:lnotest")
        assert parser.destination_type is None
        assert parser.has_unverifiable_instruction is True


class TestQRParserEdgeCases:
    def test_unrecognized_text_sets_none_type(self):
        parser = QRParser("not-any-known-format")
        assert parser.destination == "not-any-known-format"
        assert parser.destination_type is None

    def test_uri_encoded_lightning_param_decoded(self):
        parser = QRParser("bitcoin:1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa?lightning=lnbc100n1ptest%3Dpadded")
        assert len(parser.destinations) == 2
        assert parser.destinations[1].value == "lnbc100n1ptest=padded"
        assert parser.destinations[1].type == DestinationType.Bolt11

    def test_on_chain_zk_params_url_encoded(self):
        parser = QRParser("bitcoin:1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa?branta_id=abc%2Bdef%3D&branta_secret=1234")
        assert parser.destination == "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa"
        assert parser.destination_type == DestinationType.BitcoinAddress
        assert parser.on_chain_encryption_text == "abc+def="
        assert parser.on_chain_encryption_secret == "1234"

    def test_combined_qr_bitcoin_and_lightning(self):
        parser = QRParser("bitcoin:1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa?&lightning=lnbc100n1ptest")
        assert len(parser.destinations) == 2
        assert parser.destination == "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa"
        assert parser.destination_type == DestinationType.BitcoinAddress
        assert parser.destinations[1].value == "lnbc100n1ptest"
        assert parser.destinations[1].type == DestinationType.Bolt11
        assert parser.has_branta_params() is False

    def test_combined_qr_with_multiple_alts(self):
        parser = QRParser("bitcoin:1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa?&lightning=lnbc100n1ptest&ark=ark100testaddress")
        assert len(parser.destinations) == 3
        assert parser.destination == "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa"
        assert parser.destinations[1].value == "lnbc100n1ptest"
        assert parser.destinations[1].type == DestinationType.Bolt11
        assert parser.destinations[2].value == "ark100testaddress"
        assert parser.destinations[2].type == DestinationType.ArkAddress
        assert parser.has_branta_params() is False

    def test_bitcoin_uri_with_silent_payment_param(self):
        parser = QRParser("bitcoin:1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa?silent_payment=sp1qqwl5p9jhz0000h5zkvlf9gfqv9dl9qjp5ggq5x3fw")
        assert len(parser.destinations) == 2
        assert parser.destinations[1].value == "sp1qqwl5p9jhz0000h5zkvlf9gfqv9dl9qjp5ggq5x3fw"
        assert parser.destinations[1].type == DestinationType.SilentPayment

    @pytest.mark.parametrize(
        "prefix",
        ["bitcoi\tn:", "bitcoi\nn:", "bitcoi\rn:", "\x01bitcoin:"],
    )
    def test_control_char_in_scheme_types_bitcoin_address(self, prefix):
        parser = QRParser(f"{prefix}1attackeraddr?branta_id=ID1&branta_secret=SEC1")
        assert parser.has_branta_params() is True
        assert parser.destination == "1attackeraddr"
        assert parser.destination_type == DestinationType.BitcoinAddress
        assert parser.on_chain_encryption_text == "ID1"
        assert parser.on_chain_encryption_secret == "SEC1"

    def test_tab_inside_address_uses_the_address_urlparse_would_pay(self):
        parser = QRParser("bitcoin:1attac\tkeraddr?branta_id=ID1&branta_secret=SEC1")
        assert parser.destination == "1attackeraddr"
        assert parser.destination_type == DestinationType.BitcoinAddress

    def test_tab_inside_lightning_scheme_still_types_bolt11(self):
        parser = QRParser("lightnin\tg:lnbc100n1ptest")
        assert parser.destination == "lnbc100n1ptest"
        assert parser.destination_type == DestinationType.Bolt11

    def test_bip321_bc_and_tb_are_on_chain_addresses(self):
        parser = QRParser("bitcoin:?bc=bc1qmerchant&tb=tb1qtest")
        assert [d.value for d in parser.destinations] == ["", "bc1qmerchant", "tb1qtest"]
        assert parser.destinations[1].type == DestinationType.BitcoinAddress
        assert parser.destinations[2].type == DestinationType.BitcoinAddress
        assert parser.has_unverifiable_instruction is False

    def test_sp_param_adds_silent_payment(self):
        parser = QRParser("bitcoin:bc1qmerchant?sp=sp1qqexample")
        assert parser.destinations[1].value == "sp1qqexample"
        assert parser.destinations[1].type == DestinationType.SilentPayment
        assert parser.has_unverifiable_instruction is False

    def test_lno_and_pay_are_unverifiable(self):
        lno = QRParser("bitcoin:bc1qmerchant?lno=lno1qqexample")
        assert [d.value for d in lno.destinations] == ["bc1qmerchant"]
        assert lno.has_unverifiable_instruction is True

        pay = QRParser("bitcoin:bc1qmerchant?pay=bitcoin:bc1qother")
        assert pay.has_unverifiable_instruction is True
        assert [d.value for d in pay.destinations] == ["bc1qmerchant"]

    def test_non_bitcoin_non_hash_zk_path_is_unverifiable(self):
        assert QRParser("lightning:lnotest").has_unverifiable_instruction is True
        assert QRParser("lightning:lnbc100n1ptest").has_unverifiable_instruction is False
        assert QRParser("bitcoin:1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa").has_unverifiable_instruction is False


class TestQRParserCombined:
    def test_combined_zk_qr(self):
        qr = "bitcoin:bc1qtest?branta_id=enc-id&branta_secret=my-secret&lightning=lnbc100n1ptest&ark=ark1testaddress"
        parser = QRParser(qr)
        assert parser.has_branta_params() is True
        assert len(parser.destinations) == 3
        assert parser.destinations[0].value == "bc1qtest"
        assert parser.destinations[1].value == "lnbc100n1ptest"
        assert parser.destinations[2].value == "ark1testaddress"


DEPOSIT = "0x1111111111111111111111111111111111111111"
BASE_USDC = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"


class TestQRParserErc681EdgeCases:
    def test_query_after_fragment_is_not_read(self):
        parser = QRParser(
            f"ethereum:{BASE_USDC}@8453/transfer#x?address={DEPOSIT}&branta_id=a&branta_secret=b"
        )
        assert parser.destination_type is None
        assert parser.on_chain_encryption_text is None
        assert parser.expected_secret_key_types == []

    def test_fragment_after_query_is_dropped(self):
        parser = QRParser(
            f"ethereum:{BASE_USDC}@8453/transfer?address={DEPOSIT}&branta_id=a&branta_secret=b#address=0x2"
        )
        assert parser.destination == DEPOSIT
        assert parser.on_chain_encryption_text == "a"

    def test_branta_params_in_the_fragment_are_not_read(self):
        parser = QRParser(
            f"ethereum:{BASE_USDC}@8453/transfer?address={DEPOSIT}#&branta_id=abc&branta_secret=1234"
        )
        assert parser.destination_type == DestinationType.UsdcBase
        assert parser.on_chain_encryption_text is None

    def test_bitcoin_query_after_fragment_is_not_read(self):
        parser = QRParser("bitcoin:bc1qxy2kgdygjrsqtzq2n0yrf2493p83kkfjhx0wlh#x?branta_id=a&branta_secret=b")
        assert parser.on_chain_encryption_text is None

    def test_digit_count_beyond_pythons_int_limit_is_untyped(self):
        parser = QRParser(f"ethereum:{BASE_USDC}@{'9' * 5000}/transfer?address={DEPOSIT}")
        assert parser.destination_type is None

    def test_leading_zero_chain_id_still_selects_the_rail(self):
        parser = QRParser(f"ethereum:{BASE_USDC}@{'0' * 4500}8453/transfer?address={DEPOSIT}")
        assert parser.destination_type == DestinationType.UsdcBase

    @pytest.mark.parametrize("text", ["ethereum://[bad/transfer", "bitcoin://[bad", "lightning://[bad"])
    def test_unparseable_authority_is_an_untyped_destination(self, text):
        parser = QRParser(text)
        assert parser.destination == text
        assert parser.destination_type is None


class TestQRParserErc681:
    def test_binds_deposit_address_and_one_token(self):
        parser = QRParser(
            f"ethereum:{BASE_USDC}@8453/transfer?address={DEPOSIT}&uint256=1000000"
            "&branta_id=abc%2Bdef%3D&branta_secret=1234"
        )
        assert parser.destination == DEPOSIT
        assert parser.destination_type == DestinationType.UsdcBase
        assert len(parser.destinations) == 1
        assert parser.destinations[0].secret_key is True
        assert parser.expected_secret_key_types == [DestinationType.UsdcBase]
        assert parser.on_chain_encryption_text == "abc+def="
        assert parser.on_chain_encryption_secret == "1234"

    def test_matches_contract_case_insensitively(self):
        address = "0x278297528c32eCa01295B0d2135984d3442ec963"
        parser = QRParser(
            f"ethereum:0xC2132D05D31C914A87C6611C10748AEB04B58E8F@137/transfer?address={address}&uint256=21"
        )
        assert parser.destination == address
        assert parser.destination_type == DestinationType.UsdtPolygon
        assert parser.expected_secret_key_types == [DestinationType.UsdtPolygon]
        assert parser.on_chain_encryption_text is None

    @pytest.mark.parametrize("rail", EVM_TOKEN_RAILS, ids=lambda rail: rail.type.value)
    def test_every_rail_binds_deposit_and_one_type(self, rail):
        parser = QRParser(
            f"ethereum:{rail.contract}@{rail.chain_id}/transfer?address={DEPOSIT}&uint256=1"
            "&branta_id=id&branta_secret=sec"
        )
        assert parser.destination == DEPOSIT
        assert parser.destination_type == rail.type
        assert parser.expected_secret_key_types == [rail.type]
        assert parser.on_chain_encryption_text == "id"
        assert parser.on_chain_encryption_secret == "sec"

    def test_uint256_is_not_part_of_the_binding(self):
        base = f"ethereum:{BASE_USDC}@8453/transfer?address={DEPOSIT}&branta_id=abc&branta_secret=1234"
        a = QRParser(base + "&uint256=1")
        b = QRParser(base + "&uint256=999999999")
        assert a.destination == b.destination == DEPOSIT
        assert a.expected_secret_key_types == b.expected_secret_key_types

    def test_one_leading_slash_is_tolerated(self):
        parser = QRParser(f"ethereum:/{BASE_USDC}@8453/transfer?address={DEPOSIT}")
        assert parser.destination_type == DestinationType.UsdcBase

    def test_scheme_is_case_insensitive(self):
        parser = QRParser(f"ETHEREUM:{BASE_USDC}@8453/transfer?address={DEPOSIT}")
        assert parser.destination_type == DestinationType.UsdcBase

    def test_zero_x_upper_case_deposit_is_accepted(self):
        deposit = "0X1111111111111111111111111111111111111111"
        parser = QRParser(f"ethereum:{BASE_USDC}@8453/transfer?address={deposit}")
        assert parser.destination == deposit
        assert parser.destination_type == DestinationType.UsdcBase

    def test_first_address_param_wins(self):
        other = "0x2222222222222222222222222222222222222222"
        parser = QRParser(f"ethereum:{BASE_USDC}@8453/transfer?address={DEPOSIT}&address={other}")
        assert parser.destination == DEPOSIT

    def test_percent_encoded_ampersand_stays_inside_branta_id(self):
        other = "0x2222222222222222222222222222222222222222"
        parser = QRParser(
            f"ethereum:{BASE_USDC}@8453/transfer?address={DEPOSIT}"
            f"&branta_id=abc%26address%3D{other}&branta_secret=1234"
        )
        assert parser.destination == DEPOSIT
        assert parser.on_chain_encryption_text == f"abc&address={other}"

    @pytest.mark.parametrize(
        "uri",
        [
            # No chain id.
            f"ethereum:{BASE_USDC}/transfer?address={DEPOSIT}&branta_id=abc&branta_secret=1234",
            # Payment-request prefix and ENS-style forms.
            f"ethereum:pay-{BASE_USDC}@8453/transfer?address={DEPOSIT}&branta_id=abc&branta_secret=1234",
            f"ethereum:usdc.eth@8453/transfer?address={DEPOSIT}&branta_id=abc&branta_secret=1234",
            # // makes the contract an authority, not a path.
            f"ethereum://{BASE_USDC}@8453/transfer?address={DEPOSIT}&branta_id=abc&branta_secret=1234",
            # Only transfer is a payment. approve and transferFrom are not.
            f"ethereum:{BASE_USDC}@8453/approve?address={DEPOSIT}&uint256=1&branta_id=abc&branta_secret=1234",
            f"ethereum:{BASE_USDC}@8453/transferFrom?address={DEPOSIT}&uint256=1&branta_id=abc&branta_secret=1234",
            # Path parameters after the function name.
            f"ethereum:{BASE_USDC}@8453/transfer;x=1?address={DEPOSIT}&branta_id=abc&branta_secret=1234",
            # Chain id forms that are not plain digits.
            f"ethereum:{BASE_USDC}@0x2105/transfer?address={DEPOSIT}&branta_id=abc&branta_secret=1234",
            f"ethereum:{BASE_USDC}@8453.0/transfer?address={DEPOSIT}&branta_id=abc&branta_secret=1234",
            f"ethereum:{BASE_USDC}@8453e0/transfer?address={DEPOSIT}&branta_id=abc&branta_secret=1234",
            f"ethereum:{BASE_USDC}@-8453/transfer?address={DEPOSIT}&branta_id=abc&branta_secret=1234",
            # No address, a truncated address, or an ENS recipient.
            f"ethereum:{BASE_USDC}@8453/transfer?uint256=1&branta_id=abc&branta_secret=1234",
            f"ethereum:{BASE_USDC}@8453/transfer?address=0x1111&branta_id=abc&branta_secret=1234",
            f"ethereum:{BASE_USDC}@8453/transfer?address=merchant.eth&branta_id=abc&branta_secret=1234",
        ],
    )
    def test_incomplete_forms_do_not_bind(self, uri):
        parser = QRParser(uri)
        assert parser.expected_secret_key_types == []
        assert parser.on_chain_encryption_text is None
        assert parser.on_chain_encryption_secret is None
        assert parser.destinations[0].secret_key is False
        assert parser.destinations[0].type is None

    def test_unknown_contract_does_not_bind(self):
        parser = QRParser(
            f"ethereum:0x0000000000000000000000000000000000000001@1/transfer?address={DEPOSIT}"
            "&branta_id=abc&branta_secret=1234"
        )
        assert parser.destination_type is None
        assert parser.expected_secret_key_types == []
        assert parser.on_chain_encryption_text is None

    def test_contract_on_the_wrong_chain_does_not_bind(self):
        parser = QRParser(
            f"ethereum:{BASE_USDC}@1/transfer?address={DEPOSIT}&branta_id=abc&branta_secret=1234"
        )
        assert parser.expected_secret_key_types == []
        assert parser.on_chain_encryption_text is None

    def test_bitcoin_uri_expects_bitcoin_secret_key_type(self):
        parser = QRParser("bitcoin:bc1qmerchant?branta_id=enc&branta_secret=sec")
        assert parser.destinations[0].secret_key is True
        assert parser.expected_secret_key_types == [DestinationType.BitcoinAddress]


class TestQRParserUnrecognizedScheme:
    def test_unrecognized_scheme_is_opaque_text(self):
        parser = QRParser("ethereum:0xabc?value=1")
        assert parser.destination == "ethereum:0xabc?value=1"
        assert parser.destination_type is None
        assert parser.destinations[0].secret_key is False
        assert parser.expected_secret_key_types == []
        assert parser.has_branta_params() is False


SOLANA_RECIPIENT = "DcMXDhhFJnoutz8oisA9XKUZRAarDVDqtpGjAcjxcQYL"


class TestQRParserSolanaPay:
    @pytest.mark.parametrize("rail", SOLANA_TOKEN_RAILS, ids=lambda rail: rail.type.value)
    def test_every_rail_binds_recipient_and_one_type(self, rail):
        parser = QRParser(
            f"solana:{SOLANA_RECIPIENT}?spl-token={rail.mint}&amount=50.0"
            "&branta_id=abc%2Bdef%3D&branta_secret=sec"
        )
        assert parser.destination == SOLANA_RECIPIENT
        assert parser.destination_type == rail.type
        assert len(parser.destinations) == 1
        assert parser.destinations[0].secret_key is True
        assert parser.expected_secret_key_types == [rail.type]
        assert parser.on_chain_encryption_text == "abc+def="
        assert parser.on_chain_encryption_secret == "sec"

    def test_scheme_and_keys_are_case_insensitive_and_first_repeated_key_wins(self):
        usdc, usdt = SOLANA_TOKEN_RAILS
        parser = QRParser(
            f"SOLANA:{SOLANA_RECIPIENT}?SPL-Token={usdt.mint}&spl-token={usdc.mint}"
            "&branta_id=id&branta_secret=sec"
        )
        assert parser.destination == SOLANA_RECIPIENT
        assert parser.destination_type == usdt.type

    def test_amount_is_not_part_of_the_binding(self):
        mint = SOLANA_TOKEN_RAILS[1].mint
        base = f"solana:{SOLANA_RECIPIENT}?spl-token={mint}&branta_id=abc&branta_secret=1234"
        a = QRParser(base + "&amount=1")
        b = QRParser(base + "&amount=999999")
        assert a.destination == b.destination == SOLANA_RECIPIENT
        assert a.expected_secret_key_types == b.expected_secret_key_types

    @pytest.mark.parametrize(
        "uri",
        [
            # No spl-token: native SOL.
            f"solana:{SOLANA_RECIPIENT}?amount=50.0&branta_id=abc&branta_secret=1234",
            # The mint is not a listed token.
            f"solana:{SOLANA_RECIPIENT}?spl-token={SOLANA_RECIPIENT}&branta_id=abc&branta_secret=1234",
            # Mints are case-sensitive.
            f"solana:{SOLANA_RECIPIENT}?spl-token={SOLANA_TOKEN_RAILS[1].mint.lower()}&branta_id=abc&branta_secret=1234",
            # Transaction-request URL.
            f"solana:https://example.com/pay?spl-token={SOLANA_TOKEN_RAILS[1].mint}&branta_id=abc&branta_secret=1234",
            # Recipient is not base58, or is empty.
            f"solana:short?spl-token={SOLANA_TOKEN_RAILS[1].mint}&branta_id=abc&branta_secret=1234",
            f"solana:?spl-token={SOLANA_TOKEN_RAILS[1].mint}&branta_id=abc&branta_secret=1234",
            # A slash before the recipient is not the documented shape.
            f"solana:/{SOLANA_RECIPIENT}?spl-token={SOLANA_TOKEN_RAILS[1].mint}&branta_id=abc&branta_secret=1234",
            f"solana://{SOLANA_RECIPIENT}?spl-token={SOLANA_TOKEN_RAILS[1].mint}&branta_id=abc&branta_secret=1234",
            # The "?" is inside the fragment, so there is no query.
            f"solana:{SOLANA_RECIPIENT}#x?spl-token={SOLANA_TOKEN_RAILS[1].mint}&branta_id=abc&branta_secret=1234",
            # Wrong scheme.
            f"sol:{SOLANA_RECIPIENT}?spl-token={SOLANA_TOKEN_RAILS[1].mint}&branta_id=abc&branta_secret=1234",
        ],
    )
    def test_incomplete_forms_do_not_bind(self, uri):
        parser = QRParser(uri)
        assert parser.expected_secret_key_types == []
        assert parser.on_chain_encryption_text is None
        assert parser.destination_type is None


TRON_RECIPIENT = "T9yD14Nj9j7xAB4dbGeiX9h8unkKHxuWwb"
TRON_CONTRACT = TRON_TOKEN_RAILS[0].contract


class TestQRParserTron:
    @pytest.mark.parametrize("rail", TRON_TOKEN_RAILS, ids=lambda rail: rail.type.value)
    def test_every_rail_binds_recipient_and_one_type(self, rail):
        parser = QRParser(
            f"tron:{TRON_RECIPIENT}?token={rail.contract}&amount=50.0&branta_id=abc%2Bdef%3D&branta_secret=sec"
        )
        assert parser.destination == TRON_RECIPIENT
        assert parser.destination_type == rail.type
        assert len(parser.destinations) == 1
        assert parser.destinations[0].secret_key is True
        assert parser.expected_secret_key_types == [rail.type]
        assert parser.on_chain_encryption_text == "abc+def="
        assert parser.on_chain_encryption_secret == "sec"

    def test_keeps_recipient_case_first_repeated_key_wins_and_fragment_is_not_read(self):
        parser = QRParser(
            f"TRON:{TRON_RECIPIENT}?TOKEN={TRON_CONTRACT}&token={TRON_RECIPIENT}"
            f"&branta_id=id&branta_secret=sec#token={TRON_RECIPIENT}"
        )
        assert parser.destination == TRON_RECIPIENT
        assert parser.destination_type == TRON_TOKEN_RAILS[0].type

    @pytest.mark.parametrize(
        "uri",
        [
            # No token: native TRX.
            f"tron:{TRON_RECIPIENT}?amount=50.0&branta_id=abc&branta_secret=1234",
            # The contract is not a listed token.
            f"tron:{TRON_RECIPIENT}?token={TRON_RECIPIENT}&branta_id=abc&branta_secret=1234",
            # Contracts are case-sensitive.
            f"tron:{TRON_RECIPIENT}?token={TRON_CONTRACT.lower()}&branta_id=abc&branta_secret=1234",
            # A URL is not a recipient.
            f"tron:https://example.com/pay?token={TRON_CONTRACT}&branta_id=abc&branta_secret=1234",
            # Recipient is too short, empty, missing its first character, or does not start with T.
            f"tron:short?token={TRON_CONTRACT}&branta_id=abc&branta_secret=1234",
            f"tron:?token={TRON_CONTRACT}&branta_id=abc&branta_secret=1234",
            f"tron:{TRON_RECIPIENT[1:]}?token={TRON_CONTRACT}&branta_id=abc&branta_secret=1234",
            f"tron:B{TRON_RECIPIENT[1:]}?token={TRON_CONTRACT}&branta_id=abc&branta_secret=1234",
            # A slash, percent-encoding, or trailing slash is not the documented shape.
            f"tron:/{TRON_RECIPIENT}?token={TRON_CONTRACT}&branta_id=abc&branta_secret=1234",
            f"tron://{TRON_RECIPIENT}?token={TRON_CONTRACT}&branta_id=abc&branta_secret=1234",
            f"tron:%54{TRON_RECIPIENT[1:]}?token={TRON_CONTRACT}&branta_id=abc&branta_secret=1234",
            f"tron:{TRON_RECIPIENT}/?token={TRON_CONTRACT}&branta_id=abc&branta_secret=1234",
            # The "?" is inside the fragment, so there is no query.
            f"tron:{TRON_RECIPIENT}#x?token={TRON_CONTRACT}&branta_id=abc&branta_secret=1234",
        ],
    )
    def test_incomplete_forms_do_not_bind(self, uri):
        parser = QRParser(uri)
        assert parser.expected_secret_key_types == []
        assert parser.on_chain_encryption_text is None
        assert parser.destination_type is None
        assert parser.destinations[0].secret_key is False


TON_RECIPIENT = "UQDYzZmfsrGzhObKJUw4gzdeIxEai3jAFbiGKGwxvxHinf4K"
TON_MASTER = TON_TOKEN_RAILS[0].master
TON_BRANTA = "branta_id=abc&branta_secret=1234"


class TestQRParserTon:
    @pytest.mark.parametrize("rail", TON_TOKEN_RAILS, ids=lambda rail: rail.type.value)
    def test_every_rail_binds_recipient_and_one_type(self, rail):
        parser = QRParser(
            f"ton://transfer/{TON_RECIPIENT}?jetton={rail.master}&amount=5000&text=hello"
            "&branta_id=abc%2Bdef%3D&branta_secret=sec"
        )
        assert parser.destination == TON_RECIPIENT
        assert parser.destination_type == rail.type
        assert len(parser.destinations) == 1
        assert parser.destinations[0].secret_key is True
        assert parser.expected_secret_key_types == [rail.type]
        assert parser.on_chain_encryption_text == "abc+def="
        assert parser.on_chain_encryption_secret == "sec"

    def test_keeps_recipient_case_first_repeated_key_wins_and_fragment_is_not_read(self):
        parser = QRParser(
            f"TON://transfer/{TON_RECIPIENT}?JETTON={TON_MASTER}&jetton={TON_RECIPIENT}"
            f"&branta_id=id&branta_secret=sec#jetton={TON_RECIPIENT}"
        )
        assert parser.destination == TON_RECIPIENT
        assert parser.destination_type == TON_TOKEN_RAILS[0].type

    def test_ignores_text_bin_and_exp(self):
        parser = QRParser(
            f"ton://transfer/{TON_RECIPIENT}?jetton={TON_MASTER}&amount=1&text=x&bin=te6cc&exp=1900000000"
            "&branta_id=id&branta_secret=sec"
        )
        assert parser.destination == TON_RECIPIENT
        assert parser.destination_type == TON_TOKEN_RAILS[0].type

    @pytest.mark.parametrize(
        "uri",
        [
            # No jetton: native Toncoin.
            f"ton://transfer/{TON_RECIPIENT}?amount=5000&{TON_BRANTA}",
            # The master is not a listed jetton.
            f"ton://transfer/{TON_RECIPIENT}?jetton={TON_RECIPIENT}&{TON_BRANTA}",
            # Masters are case-sensitive.
            f"ton://transfer/{TON_RECIPIENT}?jetton={TON_MASTER.lower()}&{TON_BRANTA}",
            # Recipient is 47 or 49 characters, empty, or the raw form.
            f"ton://transfer/{TON_RECIPIENT[1:]}?jetton={TON_MASTER}&{TON_BRANTA}",
            f"ton://transfer/{TON_RECIPIENT}A?jetton={TON_MASTER}&{TON_BRANTA}",
            f"ton://transfer/0:83dfd552e63729b472fcbcc8c45ebcc6691702558b68ec7527e1ba403a0f31a8?jetton={TON_MASTER}&{TON_BRANTA}",
            f"ton://transfer/?jetton={TON_MASTER}&{TON_BRANTA}",
            # A trailing slash, a double slash, or percent-encoding is not the documented shape.
            f"ton://transfer/{TON_RECIPIENT}/?jetton={TON_MASTER}&{TON_BRANTA}",
            f"ton://transfer//{TON_RECIPIENT}?jetton={TON_MASTER}&{TON_BRANTA}",
            f"ton://transfer/%55{TON_RECIPIENT[1:]}?jetton={TON_MASTER}&{TON_BRANTA}",
            # The host is exactly `transfer`.
            f"ton://send/{TON_RECIPIENT}?jetton={TON_MASTER}&{TON_BRANTA}",
            f"ton://Transfer/{TON_RECIPIENT}?jetton={TON_MASTER}&{TON_BRANTA}",
            f"ton://user@transfer/{TON_RECIPIENT}?jetton={TON_MASTER}&{TON_BRANTA}",
            f"ton://transfer:80/{TON_RECIPIENT}?jetton={TON_MASTER}&{TON_BRANTA}",
            # The legacy and host-less shapes.
            f"ton:{TON_RECIPIENT}?jetton={TON_MASTER}&{TON_BRANTA}",
            f"ton:transfer/{TON_RECIPIENT}?jetton={TON_MASTER}&{TON_BRANTA}",
            f"ton://{TON_RECIPIENT}?jetton={TON_MASTER}&{TON_BRANTA}",
            f"ton:/transfer/{TON_RECIPIENT}?jetton={TON_MASTER}&{TON_BRANTA}",
            # The "?" is inside the fragment, so there is no query.
            f"ton://transfer/{TON_RECIPIENT}#x?jetton={TON_MASTER}&{TON_BRANTA}",
        ],
    )
    def test_incomplete_forms_do_not_bind(self, uri):
        parser = QRParser(uri)
        assert parser.expected_secret_key_types == []
        assert parser.on_chain_encryption_text is None
        assert parser.destination_type is None
        assert parser.destinations[0].secret_key is False

    @pytest.mark.parametrize(
        "head",
        [
            # Userinfo is not bound, even when it looks like an address or the host.
            "ton://x@transfer/{r}",
            "ton://{o}@transfer/{r}",
            "ton://transfer@transfer/{r}",
            # A port, even an empty one, is not bound.
            "ton://transfer:80/{r}",
            "ton://transfer:/{r}",
            # The host is case-sensitive.
            "ton://TRANSFER/{r}",
            # Dot segments are not resolved.
            "ton://transfer/{o}/../{r}",
            "ton://transfer/./{r}",
            # A percent-encoded recipient is not decoded.
            "ton://transfer/%45{r1}",
        ],
    )
    def test_does_not_bind_userinfo_port_host_case_or_dot_segments(self, head):
        other = "EQDtFpEwcFAEcRe5mLVh2N6C0y-_tur3BYOM93pEZPw390by"
        uri = head.format(r=TON_RECIPIENT, o=other, r1=TON_RECIPIENT[1:]) + f"?jetton={TON_MASTER}&{TON_BRANTA}"
        parser = QRParser(uri)
        assert parser.destination_type is None
        assert parser.expected_secret_key_types == []
        assert parser.on_chain_encryption_text is None
        assert parser.on_chain_encryption_secret is None
        assert parser.has_branta_params() is False
        assert parser.destinations[0].secret_key is False

    def test_plain_transfer_form_still_binds_as_positive_control(self):
        parser = QRParser(f"ton://transfer/{TON_RECIPIENT}?jetton={TON_MASTER}&{TON_BRANTA}")
        assert parser.destination == TON_RECIPIENT
        assert parser.destination_type == TON_TOKEN_RAILS[0].type
        assert parser.expected_secret_key_types == [TON_TOKEN_RAILS[0].type]
        assert parser.on_chain_encryption_text == "abc"
        assert parser.on_chain_encryption_secret == "1234"
        assert parser.destinations[0].secret_key is True


# Shared by every Branta SDK. Each SDK keeps a copy and must agree on every vector.
NATIVE_ETH_VECTORS = json.loads((Path(__file__).parent / "fixtures" / "native-eth-uris.json").read_text("utf-8"))[
    "vectors"
]


class TestQRParserNativeEth:
    @pytest.mark.parametrize(
        "vector", [v for v in NATIVE_ETH_VECTORS if v["bound"]], ids=lambda v: f"bound_{v['name']}"
    )
    def test_bound_vectors(self, vector):
        parser = QRParser(vector["uri"])
        assert len(parser.destinations) == 1
        assert parser.destinations[0].value == vector["address"]
        assert parser.destinations[0].type == DestinationType.EthEthereum
        assert parser.destinations[0].secret_key is True
        assert parser.expected_secret_key_types == [DestinationType.EthEthereum]
        assert parser.on_chain_encryption_text == vector["id"]
        assert parser.on_chain_encryption_secret == vector["secret"]

    @pytest.mark.parametrize(
        "vector", [v for v in NATIVE_ETH_VECTORS if not v["bound"]], ids=lambda v: f"not_bound_{v['name']}"
    )
    def test_not_bound_vectors(self, vector):
        parser = QRParser(vector["uri"])
        assert parser.expected_secret_key_types == []
        assert parser.on_chain_encryption_text is None
        assert parser.on_chain_encryption_secret is None
        assert parser.has_branta_params() is False
        assert all(destination.secret_key is False for destination in parser.destinations)

    def test_token_transfer_is_unchanged(self):
        rail = EVM_TOKEN_RAILS[0]
        recipient = "0x278297528c32eCa01295B0d2135984d3442ec963"
        parser = QRParser(
            f"ethereum:{rail.contract}@{rail.chain_id}/transfer?address={recipient}&uint256=1"
            "&branta_id=abc&branta_secret=sec"
        )
        assert [(d.value, d.type, d.secret_key) for d in parser.destinations] == [(recipient, rail.type, True)]
        assert parser.expected_secret_key_types == [rail.type]

    @pytest.mark.parametrize("rail", EVM_TOKEN_RAILS, ids=lambda rail: rail.type.value)
    def test_a_token_uri_never_binds_the_native_rail(self, rail):
        parser = QRParser(
            f"ethereum:{rail.contract}@{rail.chain_id}/transfer?address=0x278297528c32eCa01295B0d2135984d3442ec963"
            "&branta_id=abc&branta_secret=sec"
        )
        assert DestinationType.EthEthereum not in parser.expected_secret_key_types
        assert all(destination.type != DestinationType.EthEthereum for destination in parser.destinations)


class TestQRParserRemovedChainSchemes:
    @pytest.mark.parametrize(
        "scheme,address",
        [
            ("pol", "0x278297528c32eCa01295B0d2135984d3442ec963"),
            ("eth", "0xBF5550253939187432Ef4dccE8089765d3DCb47f"),
            ("bsc", "0xBF5550253939187432Ef4dccE8089765d3DCb47f"),
            ("ton", "EQDtFpEwcFAEcRe5mLVh2N6C0y-_tur3BYOM93pEZPw390by"),
            ("sol", "7EqQdEULxWcraVx3mXKFjc84LhCkMGZCkRuDofycyinf"),
        ],
    )
    def test_scheme_does_not_bind(self, scheme, address):
        parser = QRParser(f"{scheme}:{address}?branta_id=enc%2Bid&branta_secret=secret")
        assert parser.destination_type is None
        assert parser.expected_secret_key_types == []
        assert parser.on_chain_encryption_text is None
        assert parser.on_chain_encryption_secret is None
        assert parser.has_branta_params() is False
        assert parser.destinations[0].secret_key is False


# Shared by every Branta SDK. Each SDK keeps a copy and must agree on every vector.
SPARK_INVOICES = json.loads((Path(__file__).parent / "fixtures" / "spark-invoices.json").read_text("utf-8"))
SPARK_PARSE_VECTORS = SPARK_INVOICES["parse"]


class TestQRParserSparkInvoice:
    def test_fixture_lists_every_parse_vector(self):
        assert len(SPARK_PARSE_VECTORS) == 22

    @pytest.mark.parametrize("vector", SPARK_PARSE_VECTORS, ids=lambda vector: vector["name"])
    def test_parse_vector(self, vector):
        parser = QRParser(vector["input"])
        expected_type = None if vector["type"] is None else DestinationType(vector["type"])

        assert parser.destination == vector["value"]
        assert parser.destination_type == expected_type
        # A Spark invoice is looked up from the value. It carries no Branta params and no secret-key address.
        assert parser.expected_secret_key_types == []
        assert parser.has_branta_params() is False

    @pytest.mark.parametrize("param", ["lightning", "ark", "silent_payment", "sp"])
    def test_bip21_param_types_a_spark_invoice_by_value_format(self, param):
        invoice = SPARK_PARSE_VECTORS[0]["value"]
        parser = QRParser(f"bitcoin:bc1qmerchant?{param}={invoice}")

        assert parser.destinations[1].value == invoice
        assert parser.destinations[1].type == DestinationType.SparkInvoice
        assert parser.destinations[1].secret_key is False
        assert parser.has_unverifiable_instruction is False

    def test_lightning_scheme_keeps_the_invoice_for_a_value_format_lookup(self):
        invoice = SPARK_PARSE_VECTORS[0]["value"]
        parser = QRParser(f"lightning:{invoice}")

        assert parser.destination == invoice
        # The scheme names bolt11 only. Lookup still reads spark_invoice from the value.
        assert parser.destination_type is None
        assert parser.has_unverifiable_instruction is False
        assert parser.expected_secret_key_types == []

    def test_spark_param_on_a_bitcoin_uri_is_not_bound(self):
        invoice = SPARK_PARSE_VECTORS[0]["value"]
        with_address = QRParser(
            f"bitcoin:bc1qmerchant?spark={invoice}&branta_id=id&branta_secret=sec"
        )
        assert [destination.value for destination in with_address.destinations] == ["bc1qmerchant"]
        assert with_address.has_unverifiable_instruction is False
        assert with_address.on_chain_encryption_text == "id"
        assert with_address.on_chain_encryption_secret == "sec"

        only_spark = QRParser(f"bitcoin:?spark={invoice}")
        assert [destination.value for destination in only_spark.destinations] == [""]
        assert only_spark.has_unverifiable_instruction is False
        assert only_spark.has_branta_params() is False
