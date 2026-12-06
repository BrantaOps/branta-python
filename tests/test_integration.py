"""
Integration tests against live Branta endpoints.

Skipped unless BRANTA_RUN_INTEGRATION=1 — local `pytest` and PR CI must not hit Guardrail.
Run with: BRANTA_RUN_INTEGRATION=1 pytest tests/test_integration.py -v

Fixtures are the published example QR codes. See the developer docs.
"""
from __future__ import annotations

import os

import pytest

from branta.enums import BrantaEnvironment, DestinationType, VerifyStatus
from tests.live_helpers import make_service

pytestmark = pytest.mark.skipif(
    os.environ.get("BRANTA_RUN_INTEGRATION") != "1",
    reason="Live lookups skipped unless BRANTA_RUN_INTEGRATION=1",
)

TIMEOUT = 15


@pytest.mark.timeout(TIMEOUT)
class TestProduction:
    ON_CHAIN = "bitcoin:bc1qu3k6geqdjncaarsu2vq56tt8php5vsug9kasmq"
    LIGHTNING = (
        "lightning:lnbc17760n1p4r4tqupp5yuapqmxldkc8smuwa6t8shkdg9gezulu0vc7htepfsvweph8kqfsdphgfexzmn5vysyge"
        "tkv4kx7ur9wgsyc6t8dp6xu6twvusy27rpd4cxcegcqzzsxq97zvuqsp53564rg6w4xjqy7jamcfqxyy83a0j8nzfs0wpevs3"
        "7t5ln49q6hrs9qxpqysgq47hpqmv34g25le8sceq9jdvul2nz7ucyu0vucv56nlfe40x7n3jsu8duxjrn6tgvdspt872crk9ze"
        "atafznm9c57m039z7wyx6g3njsqkchkdh"
    )
    BRANTA_ON_CHAIN = (
        "bitcoin:bc1q6745z6cy3u0k9nprurh3x804c4r7u3u8vxca2n"
        "?branta_id=Qy4e3KJ9yRs%2BVWq59aSTC6o%2F6vbCnw0v7ZutEs1mxjpGM2i5DgVVl7G0TwFO9CqQ1ws3zNqogQu%2B2%2Bx3U%2BQ8%2FSZtwgjezw"
        "%3D%3D&branta_secret=f9b0fd20-b402-4cd2-b68f-3ae3db52dbf5"
    )
    BRANTA_LIGHTNING = (
        "lightning:lnbc17760n1p4r4flypp5k56kq3v2935rl3glkqu9vngfueud2zj87hjcff3t0kn0yrge0pfqdzjgfexzmn5vysz6gz"
        "yv4mx2mr0wpjhygzvd9nksarwd9hxwgz6v4ex7gztdehhwmr9v3nk2gz90psk6urvv5cqzzsxq97zvuqsp5hut3t0l0s5mvp9yr"
        "06v4253kqtf452z6c65s6g9sga445hc03v6s9qxpqysgqqm430zkk9uymjgvllr3aha88hc6q59etxasfqswn8r8pfm3dstlpp46"
        "azv906xtcj3wzprxup5fxn65a5wymt7zzq9sw9qdzx8rgdhcpk80nrg"
    )
    BRANTA_UNIFIED = (
        "bitcoin:bc1qu3k6geqdjncaarsu2vq56tt8php5vsug9kasmq?lightning=lnbc17760n1p4r4tqupp5yuapqmxldkc8smuwa6t8"
        "shkdg9gezulu0vc7htepfsvweph8kqfsdphgfexzmn5vysygetkv4kx7ur9wgsyc6t8dp6xu6twvusy27rpd4cxcegcqzzsxq97zvu"
        "qsp53564rg6w4xjqy7jamcfqxyy83a0j8nzfs0wpevs37t5ln49q6hrs9qxpqysgq47hpqmv34g25le8sceq9jdvul2nz7ucyu0vu"
        "cv56nlfe40x7n3jsu8duxjrn6tgvdspt872crk9zeatafznm9c57m039z7wyx6g3njsqkchkdh"
        "&branta_id=%2BbcErHkjD6aDfvhegd1CPRgQQwes64aMIqPXCRBVKP88d982zJt7TUHTq%2B11O9ij9HFzXC%2BTvh%2ByFoECrv"
        "ZKpv%2FVuGGLIA%3D%3D&branta_secret=c4ba0501-059e-459b-9b11-64d97f158291"
    )
    NOT_FOUND = "bitcoin:bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t4"
    TAMPERED = (
        "bitcoin:bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t4"
        "?branta_id=Qy4e3KJ9yRs%2BVWq59aSTC6o%2F6vbCnw0v7ZutEs1mxjpGM2i5DgVVl7G0TwFO9CqQ1ws3zNqogQu%2B2%2Bx3U%2BQ8%2FSZtwgjezw"
        "%3D%3D&branta_secret=f9b0fd20-b402-4cd2-b68f-3ae3db52dbf5"
    )

    # Tron examples from the docs. They expire 2027-12-02 and need regenerating then.
    TRON_USDT = (
        "tron:TBXSw8fM4jpQkGc6zZjsVABFpVN7UvXPdV?token=TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t&branta_id=fM8foOG94"
        "i%2BbBwS04LKo8S3RNXK%2FeHDQ6D5ynVumLn1Xg6%2FJF6h2Mv%2F4H7CKYG1w%2FkqPE7VCuRIG%2B3q35rg%3D&branta_sec"
        "ret=8a1e8a6c-8103-41ca-b70f-bcb241212bc1"
    )
    TRON_TAMPERED = (
        "tron:TD5gsCwxykWsLN9aPrq2TAfNjByuZKYp4E?token=TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t&branta_id=fM8foOG94"
        "i%2BbBwS04LKo8S3RNXK%2FeHDQ6D5ynVumLn1Xg6%2FJF6h2Mv%2F4H7CKYG1w%2FkqPE7VCuRIG%2B3q35rg%3D&branta_sec"
        "ret=8a1e8a6c-8103-41ca-b70f-bcb241212bc1"
    )
    BARE_TRON = "TBXSw8fM4jpQkGc6zZjsVABFpVN7UvXPdV"

    @pytest.fixture(autouse=True)
    def _service(self):
        self.service = make_service(BrantaEnvironment.Production)

    async def test_on_chain_plain_text_is_unknown(self):
        result = await self.service.verify(self.ON_CHAIN)
        assert result.status == VerifyStatus.Unknown
        assert result.payments is None

    async def test_lightning_matches(self):
        result = await self.service.verify(self.LIGHTNING)
        assert result.status == VerifyStatus.Match
        assert result.payments

    async def test_branta_on_chain_matches(self):
        result = await self.service.verify(self.BRANTA_ON_CHAIN)
        assert result.status == VerifyStatus.Match
        assert result.payments

    async def test_branta_lightning_matches(self):
        result = await self.service.verify(self.BRANTA_LIGHTNING)
        assert result.status == VerifyStatus.Match
        assert result.payments

    async def test_branta_unified_matches(self):
        result = await self.service.verify(self.BRANTA_UNIFIED)
        assert result.status == VerifyStatus.Match
        assert result.payments

    async def test_not_found_is_unknown(self):
        result = await self.service.verify(self.NOT_FOUND)
        assert result.status == VerifyStatus.Unknown
        assert result.payments is None

    async def test_tampered_is_tampered(self):
        result = await self.service.verify(self.TAMPERED)
        assert result.status == VerifyStatus.Tampered
        assert result.payments is None
        assert "#k-" not in result.verify_url

    async def test_tron_usdt_matches(self):
        result = await self.service.verify(self.TRON_USDT)
        assert result.status == VerifyStatus.Match
        assert result.payments
        assert [d.type.value for d in result.matched_destinations] == ["usdt_tron"]

    async def test_tron_swapped_recipient_is_tampered(self):
        result = await self.service.verify(self.TRON_TAMPERED)
        assert result.status == VerifyStatus.Tampered
        assert result.payments is None
        assert "#k-" not in result.verify_url

    async def test_bare_tron_address_is_unknown(self):
        result = await self.service.verify(self.BARE_TRON)
        assert result.status == VerifyStatus.Unknown
        assert result.payments is None


# Staging examples from the docs: one ERC-681 transfer per EVM rail, plus a swapped-address copy of five.
STAGING_EVM_MATCH = {
    "Polygon USDT": (
        "ethereum:0xc2132d05d31c914a87c6611c10748aeb04b58e8f@137/transfer?address=0x278297528c32eCa01295B0d21"
        "35984d3442ec963&uint256=50000000&branta_id=4WYE9J4TjNitdX7AL%2Fw7frpYdKGwSKHCS5zpFXl%2FlQGwpsQi4%2Fg"
        "v5MxgujPFzYMbIKqg2rtyYGpzJCllEA6Qudbi7lLkiA%3D%3D&branta_secret=c0fab1ee-1526-4efa-b991-9ee138a44cd2"
    ),
    "Polygon USDC": (
        "ethereum:0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359@137/transfer?address=0xAb5801a7D398351b8bE11C439"
        "e05C5B3259aeC9B&uint256=50000000&branta_id=8rnGGWZcg%2Fg3He1OK6yZ6OLOEyusldwIDaoPImRzWjoUGguyXKotuF8"
        "ZlGbCZN9TRqx3PdXjvHDdwffdVvIZxmZ00xJvxA%3D%3D&branta_secret=0515039f-2c31-4467-b62a-4e919079a44e"
    ),
    "Ethereum USDT": (
        "ethereum:0xdAC17F958D2ee523a2206206994597C13D831ec7@1/transfer?address=0xBF5550253939187432Ef4dccE80"
        "89765d3DCb47f&uint256=1000000&branta_id=hEdYLfbK2EqIn7Sj3Z7o6MVOcwOtPmA9eup2Xt3b58MzqVmu5RnLKh1WcEn5"
        "086MgRznzA7vtdw04YpQo9%2BJPzDATs7MGQ%3D%3D&branta_secret=a8065c37-6728-487e-b94a-58990fa494f4"
    ),
    "Ethereum USDC": (
        "ethereum:0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48@1/transfer?address=0x111111111111111111111111111"
        "1111111111112&uint256=1000000&branta_id=kZfmySkTUMNBaltxtHmPwulVBnXTWhPTV%2ByvgbwciaikaJNobP%2BQSO5l"
        "nxnhWPp1QiULnzas%2Brh%2FYCZSMotBN2lmbPDI5A%3D%3D&branta_secret=3e8ba7a8-f7b2-4ec5-bd78-aced1e2ec747"
    ),
    "BNB USDT": (
        "ethereum:0x55d398326f99059fF775485246999027B3197955@56/transfer?address=0x11111111111111111111111111"
        "11111111111113&uint256=1000000000000000000&branta_id=mkuZIr%2BgINAnuduVhc5cj5N3%2FlmqYKntp28Vl4MyEkm"
        "I%2F%2BgXFuJ3qCT4TJq4js2UkYVWQMCSa7%2Bc15%2BPqv13ncsqx9daEA%3D%3D&branta_secret=15a81c25-62dc-4dc9-8"
        "c45-4aa7965235a1"
    ),
    "BNB USDC": (
        "ethereum:0x8AC76a51cc950d9822D68b83fE1Ad97B32Cd580d@56/transfer?address=0x11111111111111111111111111"
        "11111111111114&uint256=1000000000000000000&branta_id=lnOeOCF%2BtcA3WPbDLiKThwXQjGwKXRnKleDRo7vLEpRyv"
        "feb%2BNvH9FIFXv2lppn39%2Bi%2For1aMtA%2F814DjFAg0sH2hARAzw%3D%3D&branta_secret=0edd3453-4249-4d54-aa0"
        "6-5329b6d506c7"
    ),
    "Base USDT": (
        "ethereum:0xfde4C96c8593536E31F229EA8f37b2ADa2699bb2@8453/transfer?address=0x111111111111111111111111"
        "1111111111111115&uint256=1000000&branta_id=vBvqB0uhBi6objCfmXR%2B4cvofi%2FSwC08%2BCANwZrDPFVKfTg24qB"
        "Wk6xuBoPifgofkUkK8q3n3a3Djh9nb%2Bh%2B8%2FaC%2Bh%2FjVw%3D%3D&branta_secret=5f204ca2-8c06-47ee-b339-8d"
        "f769ec4988"
    ),
    "Base USDC": (
        "ethereum:0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913@8453/transfer?address=0x111111111111111111111111"
        "1111111111111116&uint256=1000000&branta_id=4y98sndEJvATBQawsOIcank8PyVpdUhfk2X4Z7FTok6P%2BdsOZE7xY%2"
        "F%2FiIbmYFMnEwbLN%2BdcKcX0ipyFg3jKEQcb3zB%2F8XA%3D%3D&branta_secret=82af0fe5-14ce-400d-8a66-22c8bc9f"
        "2af8"
    ),
    "Arbitrum USDT": (
        "ethereum:0xFd086bC7CD5C481DCC9C85ebE478A1C0b69FCbb9@42161/transfer?address=0x11111111111111111111111"
        "11111111111111117&uint256=1000000&branta_id=mfFg02EOgLqYr8LHE%2FFUrNtHKsHbKG2qIx8flxggEoYZiYELfgMu67"
        "F2BdBsPi9HLQ6PtJPm%2FATA4GxOps2Fgby9jpe1Hg%3D%3D&branta_secret=53d713ad-f65e-4af1-b83c-b9f46500c0d5"
    ),
    "Arbitrum USDC": (
        "ethereum:0xaf88d065e77c8cC2239327C5EDb3A432268e5831@42161/transfer?address=0x11111111111111111111111"
        "11111111111111118&uint256=1000000&branta_id=SFlYfTXtcslM7BM07KJYow6YzeoijFMpQAsesIRDbphUzXsaHggmMxim"
        "xaWhv178SssuaxhbDrqHk5KJAqKXqfwKegFpbQ%3D%3D&branta_secret=e7d829e9-18da-4831-aba7-678645e22c95"
    ),
}

STAGING_EVM_TAMPERED = {
    "Tampered Polygon USDT": (
        "ethereum:0xc2132d05d31c914a87c6611c10748aeb04b58e8f@137/transfer?address=0x2222222222222222222222222"
        "222222222222222&uint256=50000000&branta_id=4WYE9J4TjNitdX7AL%2Fw7frpYdKGwSKHCS5zpFXl%2FlQGwpsQi4%2Fg"
        "v5MxgujPFzYMbIKqg2rtyYGpzJCllEA6Qudbi7lLkiA%3D%3D&branta_secret=c0fab1ee-1526-4efa-b991-9ee138a44cd2"
    ),
    "Tampered Ethereum USDT": (
        "ethereum:0xdAC17F958D2ee523a2206206994597C13D831ec7@1/transfer?address=0x222222222222222222222222222"
        "2222222222222&uint256=1000000&branta_id=hEdYLfbK2EqIn7Sj3Z7o6MVOcwOtPmA9eup2Xt3b58MzqVmu5RnLKh1WcEn5"
        "086MgRznzA7vtdw04YpQo9%2BJPzDATs7MGQ%3D%3D&branta_secret=a8065c37-6728-487e-b94a-58990fa494f4"
    ),
    "Tampered BNB USDT": (
        "ethereum:0x55d398326f99059fF775485246999027B3197955@56/transfer?address=0x22222222222222222222222222"
        "22222222222222&uint256=1000000000000000000&branta_id=mkuZIr%2BgINAnuduVhc5cj5N3%2FlmqYKntp28Vl4MyEkm"
        "I%2F%2BgXFuJ3qCT4TJq4js2UkYVWQMCSa7%2Bc15%2BPqv13ncsqx9daEA%3D%3D&branta_secret=15a81c25-62dc-4dc9-8"
        "c45-4aa7965235a1"
    ),
    "Tampered Base USDT": (
        "ethereum:0xfde4C96c8593536E31F229EA8f37b2ADa2699bb2@8453/transfer?address=0x222222222222222222222222"
        "2222222222222222&uint256=1000000&branta_id=vBvqB0uhBi6objCfmXR%2B4cvofi%2FSwC08%2BCANwZrDPFVKfTg24qB"
        "Wk6xuBoPifgofkUkK8q3n3a3Djh9nb%2Bh%2B8%2FaC%2Bh%2FjVw%3D%3D&branta_secret=5f204ca2-8c06-47ee-b339-8d"
        "f769ec4988"
    ),
    "Tampered Arbitrum USDT": (
        "ethereum:0xFd086bC7CD5C481DCC9C85ebE478A1C0b69FCbb9@42161/transfer?address=0x22222222222222222222222"
        "22222222222222222&uint256=1000000&branta_id=mfFg02EOgLqYr8LHE%2FFUrNtHKsHbKG2qIx8flxggEoYZiYELfgMu67"
        "F2BdBsPi9HLQ6PtJPm%2FATA4GxOps2Fgby9jpe1Hg%3D%3D&branta_secret=53d713ad-f65e-4af1-b83c-b9f46500c0d5"
    ),
}


# Staging Solana Pay examples from the docs. They expire 2027-12-01 and need regenerating then.
STAGING_SOLANA_MATCH = {
    "Solana USDC": (
        "solana:H7yyW3Sf7DMRwpovc3DaAsJrkrZ7qxthwdxi45V1EgvA?spl-token=EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
        "&amount=1&branta_id=1hcPwW0XevzHtnYOhdFw0AHlAOAVq54M5XrasR5t1uMngeqvm9cX6LJ%2FOZMOAuj3mVQbJjByWAYk%2BpRj"
        "%2FGbL2oPUq1hBOaRx&branta_secret=18fc5035-d9ba-40b8-a488-91e57e30d6c8"
    ),
    "Solana USDT": (
        "solana:DcMXDhhFJnoutz8oisA9XKUZRAarDVDqtpGjAcjxcQYL?spl-token=Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB"
        "&amount=1&branta_id=vk1kLGXiz5%2F%2BzcEW8m%2FFgYIwk3J8Sb33iip%2Bra2gAjMIubRpxO039LmRYVhxiTRsXOHFoWcNTNNEeKv"
        "Ad4CHOPmF0Dxb9VOk&branta_secret=0dbbefdb-241a-465f-9292-9f6ff5373ca0"
    ),
}
STAGING_SOLANA_TAMPERED = {
    "Tampered Solana USDC": (
        "solana:DcMXDhhFJnoutz8oisA9XKUZRAarDVDqtpGjAcjxcQYL?spl-token=EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
        "&amount=1&branta_id=1hcPwW0XevzHtnYOhdFw0AHlAOAVq54M5XrasR5t1uMngeqvm9cX6LJ%2FOZMOAuj3mVQbJjByWAYk%2BpRj"
        "%2FGbL2oPUq1hBOaRx&branta_secret=18fc5035-d9ba-40b8-a488-91e57e30d6c8"
    ),
    "Tampered Solana USDT": (
        "solana:H7yyW3Sf7DMRwpovc3DaAsJrkrZ7qxthwdxi45V1EgvA?spl-token=Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB"
        "&amount=1&branta_id=vk1kLGXiz5%2F%2BzcEW8m%2FFgYIwk3J8Sb33iip%2Bra2gAjMIubRpxO039LmRYVhxiTRsXOHFoWcNTNNEeKv"
        "Ad4CHOPmF0Dxb9VOk&branta_secret=0dbbefdb-241a-465f-9292-9f6ff5373ca0"
    ),
}
STAGING_BARE_SOLANA = "H7yyW3Sf7DMRwpovc3DaAsJrkrZ7qxthwdxi45V1EgvA"

# Staging Tron examples from the docs. They expire 2027-12-02 (the TON examples, 2027-12-04) and need regenerating then.
STAGING_TRON_USDT = (
    "tron:TBXSw8fM4jpQkGc6zZjsVABFpVN7UvXPdV?token=TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t&branta_id=wXFtIbtQ2"
    "Ld8ZMi4kJjdvju3HQboo%2FqvtYRHXobJPWtpb6XcqSftSezRaostYsNMvcv8U0Bw5MWMS4T9F1o%3D&branta_secret=d655f3"
    "dd-05d3-42b4-ae2f-51d550b86272"
)
STAGING_TRON_TAMPERED = (
    "tron:TD5gsCwxykWsLN9aPrq2TAfNjByuZKYp4E?token=TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t&branta_id=wXFtIbtQ2"
    "Ld8ZMi4kJjdvju3HQboo%2FqvtYRHXobJPWtpb6XcqSftSezRaostYsNMvcv8U0Bw5MWMS4T9F1o%3D&branta_secret=d655f3"
    "dd-05d3-42b4-ae2f-51d550b86272"
)
STAGING_TRON_WITHOUT_BRANTA = (
    "tron:TBXSw8fM4jpQkGc6zZjsVABFpVN7UvXPdV?token=TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t"
)
STAGING_TRON_WITHOUT_TOKEN = (
    "tron:TBXSw8fM4jpQkGc6zZjsVABFpVN7UvXPdV?branta_id=wXFtIbtQ2Ld8ZMi4kJjdvju3HQboo%2FqvtYRHXobJPWtpb6Xc"
    "qSftSezRaostYsNMvcv8U0Bw5MWMS4T9F1o%3D&branta_secret=d655f3dd-05d3-42b4-ae2f-51d550b86272"
)
STAGING_BARE_TRON = "TBXSw8fM4jpQkGc6zZjsVABFpVN7UvXPdV"

# Staging TON examples from the docs. They expire 2027-12-04 and need regenerating then.
STAGING_TON_USDT = (
    "ton://transfer/EQDtFpEwcFAEcRe5mLVh2N6C0y-_tur3BYOM93pEZPw390by?jetton=EQCxE6mUtQJKFnGfaROTKOt1lZbDiiX1kC"
    "ixRv7Nw2Id_sDs&branta_id=1gVqK%2BJEduLueAPOVVn%2FLwcfANIiPdU%2BhmruYrQcyHEPADC7oo%2BBOrJHQ6QUkekzakpKTta"
    "wdnGK4eR5GaNKndooVd2qbR2eOpC5tg%3D%3D&branta_secret=196d0478-3b6f-4214-84e6-3d01786bd367"
)
STAGING_TON_TAMPERED = (
    "ton://transfer/UQDYzZmfsrGzhObKJUw4gzdeIxEai3jAFbiGKGwxvxHinf4K?jetton=EQCxE6mUtQJKFnGfaROTKOt1lZbDiiX1kC"
    "ixRv7Nw2Id_sDs&branta_id=1gVqK%2BJEduLueAPOVVn%2FLwcfANIiPdU%2BhmruYrQcyHEPADC7oo%2BBOrJHQ6QUkekzakpKTta"
    "wdnGK4eR5GaNKndooVd2qbR2eOpC5tg%3D%3D&branta_secret=196d0478-3b6f-4214-84e6-3d01786bd367"
)
STAGING_TON_WITHOUT_BRANTA = (
    "ton://transfer/EQDtFpEwcFAEcRe5mLVh2N6C0y-_tur3BYOM93pEZPw390by?jetton=EQCxE6mUtQJKFnGfaROTKOt1lZbDiiX1kC"
    "ixRv7Nw2Id_sDs"
)
STAGING_TON_WITHOUT_JETTON = (
    "ton://transfer/EQDtFpEwcFAEcRe5mLVh2N6C0y-_tur3BYOM93pEZPw390by?branta_id=1gVqK%2BJEduLueAPOVVn%2FLwcfANI"
    "iPdU%2BhmruYrQcyHEPADC7oo%2BBOrJHQ6QUkekzakpKTtawdnGK4eR5GaNKndooVd2qbR2eOpC5tg%3D%3D&branta_secret=196d0"
    "478-3b6f-4214-84e6-3d01786bd367"
)
STAGING_BARE_TON = "EQDtFpEwcFAEcRe5mLVh2N6C0y-_tur3BYOM93pEZPw390by"

# Staging native ETH examples from the docs. They expire 2027-12-04 and need regenerating then.
STAGING_ETH_MATCH = (
    "ethereum:0x278297528c32eCa01295B0d2135984d3442ec963@1?value=10000000000000000&branta_id=5S1FWw40XxU%2FX05"
    "OI53OqGfKyOMJnLg6qqMqfCB8M8Bc1a%2B6FXhuKSeEcwr5S5w9LSGhoQqD%2FQN7NGNIeUYi%2FGU0HfpH7w%3D%3D&branta_secret"
    "=fd040b80-ffee-4407-ac47-2265b230e5cc"
)
STAGING_ETH_TAMPERED = (
    "ethereum:0x2222222222222222222222222222222222222222@1?value=10000000000000000&branta_id=5S1FWw40XxU%2FX05"
    "OI53OqGfKyOMJnLg6qqMqfCB8M8Bc1a%2B6FXhuKSeEcwr5S5w9LSGhoQqD%2FQN7NGNIeUYi%2FGU0HfpH7w%3D%3D&branta_secret"
    "=fd040b80-ffee-4407-ac47-2265b230e5cc"
)
STAGING_ETH_WITHOUT_BRANTA = "ethereum:0x278297528c32eCa01295B0d2135984d3442ec963@1?value=10000000000000000"
STAGING_ETH_WITHOUT_CHAIN_ID = (
    "ethereum:0x278297528c32eCa01295B0d2135984d3442ec963?value=10000000000000000&branta_id=5S1FWw40XxU%2FX05OI"
    "53OqGfKyOMJnLg6qqMqfCB8M8Bc1a%2B6FXhuKSeEcwr5S5w9LSGhoQqD%2FQN7NGNIeUYi%2FGU0HfpH7w%3D%3D&branta_secret="
    "fd040b80-ffee-4407-ac47-2265b230e5cc"
)
STAGING_ETH_WITH_ADDRESS_PARAM = (
    "ethereum:0x278297528c32eCa01295B0d2135984d3442ec963@1?address=0x2222222222222222222222222222222222222222&"
    "value=10000000000000000&branta_id=5S1FWw40XxU%2FX05OI53OqGfKyOMJnLg6qqMqfCB8M8Bc1a%2B6FXhuKSeEcwr5S5w9LS"
    "GhoQqD%2FQN7NGNIeUYi%2FGU0HfpH7w%3D%3D&branta_secret=fd040b80-ffee-4407-ac47-2265b230e5cc"
)
STAGING_BARE_ETH = "0x278297528c32eCa01295B0d2135984d3442ec963"


@pytest.mark.timeout(TIMEOUT)
class TestStaging:
    ON_CHAIN = "bitcoin:bc1qgw3dzmhnyvcswc9r0v0z0ajtp8ulm4nuyeahwr"
    BOLT11 = (
        "lightning:lnbc10u1p4w23tzpp50uc6g4020tt3ffp5xfpp83k0lcv2spytpymuupqrnsj0eth8jqgsdqhgfexzmn5vys8xarp"
        "va5kuecxq97zvuqsp5tj2a5fd84lhdddzfqz2lwmjqg7n9gp28yy5vtqd78muyzdt5tmsq9qypsqqcqpf6yv66fkcq609xzk0fc"
        "qx82hd7fsjhwrzj8xmq743v5lrtssrj95r94hyeumqeejgqvtxqy7ks7ec0uc5lc5zxg240xtwgzjtwkmh3aqqm8gyny"
    )
    BRANTA_ON_CHAIN = (
        "bitcoin:bc1qgw3dzmhnyvcswc9r0v0z0ajtp8ulm4nuyeahwr"
        "?branta_id=6SpYCe23r79x0t8rNvmjWqhrg8hen4xz%2FYSXhNJ9HLSYrTRPnm%2BSwAuf6NOKobnwE%2B3MQBNkyTnCtIWp"
        "KKX2E9ZUWVedig%3D%3D&branta_secret=05eb145d-b5cb-452a-9256-0bdfd9a15ffa"
    )
    TESTNET = (
        "bitcoin:tb1qshra2mlujc9wfscvn4d8aqpyqgxzl55853xg7s"
        "?branta_id=fa05KT1L6zIAYx2sHcImF3R5RilwMAXAvx%2F5u2YVBIdvnp30drV7bszFzvpdoA%2FeluN0PXbsxcsD38twzw4"
        "%2BL8MFoHxkGQ%3D%3D&branta_secret=0621110e-1ad6-483d-80b6-78697c9f6896"
    )
    ARK = "ark1qztwuhx7vpytv4dcfeqjsepx3kxstnarelmry2smrfdgt2dv87fas7gtqkk"
    SILENT_PAYMENT = (
        "sp1qqgste7k9hx0qftg6qmwlkqtwuy6cycyavzmzj85c6qdfhjdpdjtdgqjuexzk6murw56suy3e0rd2cgqvycxttddwsvgxe2usfpxumr70xc9pkqwv"
    )
    # The docs example expires 2027-12-06. A Spark address is only an identity key, so it is never looked up.
    SPARK_INVOICE = (
        "spark1pgssynwnuajy2r67vwxc9uur5zx5l6rnpx2k6mkk5nzdmxx35fve2u5gzf2ssqgjzqq6yjrrzlq8q54wj53nhqakktjz5r2ev4kxcmmhypmk7"
        "unvvssr5psgelzd9kqxrg5q5gpjqmynkf9y6x82r8g2ngsnyp9093l8ffk3d36ntnzax0k2ftg7egfqgqta0pqp5sqvrjekqrz3wket4dtskkx6dh6"
        "cqea7zmqhnej0yfn9ja0ak3cnh4cct87xns376p3ecu86tulkzd2yp5d25mmwvvzk44m790nrkfvpvwrd8jv"
    )
    SPARK_ADDRESS = "spark1pgssyuuuhnrrdjswal5c3s3rafw9w3y5dd4cjy3duxlf7hjzkp0rqx6dj6mrhu"
    BRANTA_UNIFIED = (
        "bitcoin:bc1q6745z6cy3u0k9nprurh3x804c4r7u3u8vxca2n?lightning=lnbc10u1p4w23tzpp5s6jc8gvun27un7g7q9km"
        "h2vak78r83766heesd9fepa5s56hrpsqdqhgfexzmn5vys8xarpva5kuecxq97zvuqsp5gt4k9wwdgf85g066a05zrnlkh3jc2n"
        "g3mh9mw6yw7z03l4kmqzys9qypsqqcqpf7pk6xjfksy8sqhv24es2qgtp0e88wvt2gdv2zceealhjwh0memhzktgnfhdvzc9a6k"
        "t74w5jf5c8v9t20k38snawrgngr0sjw9a58fqqn9lwtq"
        "&branta_id=NxkrlFgIvGg6f8YZmFAf8qTUza8nXfn%2Bb9H3W7czFAo5Lp4cSpgRSmJgx7P9vaOYu7lkP6XXKvTshQfkXxxRrx"
        "J%2BE7zdpA%3D%3D&branta_secret=6acf2637-511a-4b89-ba2c-f5914d7e669c"
    )
    NOT_FOUND = "bitcoin:bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t4"
    TAMPERED = (
        "bitcoin:bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t4"
        "?branta_id=6SpYCe23r79x0t8rNvmjWqhrg8hen4xz%2FYSXhNJ9HLSYrTRPnm%2BSwAuf6NOKobnwE%2B3MQBNkyTnCtIWp"
        "KKX2E9ZUWVedig%3D%3D&branta_secret=05eb145d-b5cb-452a-9256-0bdfd9a15ffa"
    )
    BARE_OX = "0x278297528c32eCa01295B0d2135984d3442ec963"

    @pytest.fixture(autouse=True)
    def _service(self):
        self.service = make_service(BrantaEnvironment.Staging)

    async def test_on_chain_plain_text_is_unknown(self):
        result = await self.service.verify(self.ON_CHAIN)
        assert result.status == VerifyStatus.Unknown
        assert result.payments is None

    async def test_bolt11_matches(self):
        result = await self.service.verify(self.BOLT11)
        assert result.status == VerifyStatus.Match
        assert result.payments

    async def test_branta_on_chain_matches(self):
        result = await self.service.verify(self.BRANTA_ON_CHAIN)
        assert result.status == VerifyStatus.Match
        assert result.payments

    async def test_testnet_matches(self):
        result = await self.service.verify(self.TESTNET)
        assert result.status == VerifyStatus.Match
        assert result.payments

    async def test_ark_matches(self):
        result = await self.service.verify(self.ARK)
        assert result.status == VerifyStatus.Match
        assert result.payments

    async def test_silent_payment_matches(self):
        result = await self.service.verify(self.SILENT_PAYMENT)
        assert result.status == VerifyStatus.Match
        assert result.payments

    async def test_spark_invoice_matches(self):
        result = await self.service.verify(self.SPARK_INVOICE)
        assert result.status == VerifyStatus.Match
        assert result.payments
        assert [destination.type for destination in result.matched_destinations] == [DestinationType.SparkInvoice]
        assert result.matched_destinations[0].value == self.SPARK_INVOICE

    async def test_uppercase_spark_invoice_matches(self):
        result = await self.service.verify(self.SPARK_INVOICE.upper())
        assert result.status == VerifyStatus.Match

    async def test_spark_address_is_unknown(self):
        result = await self.service.verify(self.SPARK_ADDRESS)
        assert result.status == VerifyStatus.Unknown
        assert result.payments is None

    async def test_branta_unified_matches(self):
        result = await self.service.verify(self.BRANTA_UNIFIED)
        assert result.status == VerifyStatus.Match
        assert result.payments

    async def test_not_found_is_unknown(self):
        result = await self.service.verify(self.NOT_FOUND)
        assert result.status == VerifyStatus.Unknown
        assert result.payments is None

    async def test_tampered_is_tampered(self):
        result = await self.service.verify(self.TAMPERED)
        assert result.status == VerifyStatus.Tampered
        assert result.payments is None
        assert "#k-" not in result.verify_url

    @pytest.mark.parametrize("name", list(STAGING_EVM_MATCH))
    async def test_evm_stablecoin_matches(self, name):
        result = await self.service.verify(STAGING_EVM_MATCH[name])
        assert result.status == VerifyStatus.Match
        assert result.payments
        assert result.matched_destinations

    @pytest.mark.parametrize("name", list(STAGING_EVM_TAMPERED))
    async def test_evm_stablecoin_swapped_address_is_tampered(self, name):
        result = await self.service.verify(STAGING_EVM_TAMPERED[name])
        assert result.status == VerifyStatus.Tampered
        assert result.payments is None
        assert "#k-" not in result.verify_url

    async def test_bare_ox_is_unknown(self):
        result = await self.service.verify(self.BARE_OX)
        assert result.status == VerifyStatus.Unknown
        assert result.payments is None

    @pytest.mark.parametrize("name", list(STAGING_SOLANA_MATCH))
    async def test_solana_stablecoin_matches(self, name):
        result = await self.service.verify(STAGING_SOLANA_MATCH[name])
        assert result.status == VerifyStatus.Match
        assert result.payments
        assert [d.type.value for d in result.matched_destinations] == [f"{name.split()[1].lower()}_solana"]

    @pytest.mark.parametrize("name", list(STAGING_SOLANA_TAMPERED))
    async def test_solana_stablecoin_swapped_recipient_is_tampered(self, name):
        result = await self.service.verify(STAGING_SOLANA_TAMPERED[name])
        assert result.status == VerifyStatus.Tampered
        assert result.payments is None
        assert "#k-" not in result.verify_url

    async def test_bare_solana_address_is_unknown(self):
        result = await self.service.verify(STAGING_BARE_SOLANA)
        assert result.status == VerifyStatus.Unknown
        assert result.payments is None

    async def test_tron_usdt_matches(self):
        result = await self.service.verify(STAGING_TRON_USDT)
        assert result.status == VerifyStatus.Match
        assert result.payments
        assert [d.type.value for d in result.matched_destinations] == ["usdt_tron"]

    async def test_tron_swapped_recipient_is_tampered(self):
        result = await self.service.verify(STAGING_TRON_TAMPERED)
        assert result.status == VerifyStatus.Tampered
        assert result.payments is None
        assert "#k-" not in result.verify_url

    @pytest.mark.parametrize(
        "uri",
        [STAGING_TRON_WITHOUT_BRANTA, STAGING_TRON_WITHOUT_TOKEN, STAGING_BARE_TRON],
        ids=["tron-without-branta", "tron-without-token", "bare-tron-address"],
    )
    async def test_tron_without_a_verifiable_form_is_unknown(self, uri):
        result = await self.service.verify(uri)
        assert result.status == VerifyStatus.Unknown
        assert result.payments is None

    async def test_ton_usdt_matches(self):
        result = await self.service.verify(STAGING_TON_USDT)
        assert result.status == VerifyStatus.Match
        assert result.payments
        assert [d.type.value for d in result.matched_destinations] == ["usdt_ton"]

    async def test_ton_swapped_recipient_is_tampered(self):
        result = await self.service.verify(STAGING_TON_TAMPERED)
        assert result.status == VerifyStatus.Tampered
        assert result.payments is None
        assert "#k-" not in result.verify_url

    @pytest.mark.parametrize(
        "uri",
        [STAGING_TON_WITHOUT_BRANTA, STAGING_TON_WITHOUT_JETTON, STAGING_BARE_TON],
        ids=["ton-without-branta", "ton-without-jetton", "bare-ton-address"],
    )
    async def test_ton_without_a_verifiable_form_is_unknown(self, uri):
        result = await self.service.verify(uri)
        assert result.status == VerifyStatus.Unknown
        assert result.payments is None

    async def test_native_eth_matches_and_binds_only_eth_ethereum(self):
        result = await self.service.verify(STAGING_ETH_MATCH)
        assert result.status == VerifyStatus.Match
        assert result.payments
        assert [d.type.value for d in result.matched_destinations] == ["eth_ethereum"]

    async def test_native_eth_swapped_recipient_is_tampered(self):
        result = await self.service.verify(STAGING_ETH_TAMPERED)
        assert result.status == VerifyStatus.Tampered
        assert result.payments is None
        assert "#k-" not in result.verify_url

    @pytest.mark.parametrize(
        "uri",
        [
            STAGING_BARE_ETH,
            STAGING_ETH_WITHOUT_BRANTA,
            STAGING_ETH_WITHOUT_CHAIN_ID,
            STAGING_ETH_WITH_ADDRESS_PARAM,
        ],
        ids=["bare-eth-address", "native-eth-without-branta", "native-eth-without-chain-id", "native-eth-with-address-param"],
    )
    async def test_native_eth_without_a_verifiable_form_is_unknown(self, uri):
        result = await self.service.verify(uri)
        assert result.status == VerifyStatus.Unknown
        assert result.payments is None


# Shared-key brand examples from the docs (staging only). Both expire 2027-12-05 and need regenerating then.
# The brand is the main card and the publishing platform comes back as parent_platform.
STAGING_BRAND_WITH_LOGO = (
    "bitcoin:bc1qgw3dzmhnyvcswc9r0v0z0ajtp8ulm4nuyeahwr?branta_id=DKc5dg1kCGEdiIO27S4p2aVKOKL804Kv3p6BslsE52o7cZk"
    "JHQj0h3%2F96w11k%2BlReBoVQRdU5jAeLvlqBb7gIjxqfBS3Rw%3D%3D&branta_secret=83e36aa5-f69d-47a3-9a9a-e6297d670f6f"
)
STAGING_BRAND_NAME_ONLY = (
    "bitcoin:bc1qgw3dzmhnyvcswc9r0v0z0ajtp8ulm4nuyeahwr?branta_id=koSht6T6MwZACBxEBXrBLNP7jyhQe47B6NdpJgRr%2BdjKkMA"
    "cK7LKNcDU65Bi%2FcK26FiDQoe1CI2CVvBPeZj3GnaWMIS3%2Fg%3D%3D&branta_secret=cef631fe-6d2a-491c-8c90-811325276a7f"
)


@pytest.mark.timeout(TIMEOUT)
class TestStagingBrands:
    @pytest.fixture(autouse=True)
    def _service(self):
        self.service = make_service(BrantaEnvironment.Staging)

    async def _only_payment(self, uri):
        result = await self.service.verify(uri)
        assert result.status == VerifyStatus.Match
        assert len(result.payments) == 1
        return result.payments[0]

    async def test_brand_with_a_logo_is_the_main_card_with_branta_as_the_parent(self):
        payment = await self._only_payment(STAGING_BRAND_WITH_LOGO)
        assert payment.platform == "Acme Coffee"
        assert payment.platform_logo_url.startswith("https://staging.guardrail.branta.pro/")
        assert payment.platform_logo_light_url is None
        assert payment.parent_platform.name == "Branta"

    async def test_brand_with_a_name_only_has_no_logo_and_does_not_borrow_the_parent_logo(self):
        payment = await self._only_payment(STAGING_BRAND_NAME_ONLY)
        assert payment.platform == "Acme Tea"
        assert payment.platform_logo_url is None
        assert payment.platform_logo_light_url is None
        assert payment.parent_platform.name == "Branta"
