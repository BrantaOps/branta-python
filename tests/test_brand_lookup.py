"""Verify of a shared-key brand lookup.

Shared by every Branta SDK. Each case in fixtures/brand-lookups.json is the raw lookup body for a brand
and what the wallet must be able to read after verify. A null expectation means the field is absent.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from branta.client import BrantaClient
from branta.enums import BrantaEnvironment, VerifyStatus
from branta.options import BrantaApiOptions
from branta.service import BrantaService
from tests.test_client import _FakeResponse, _FakeSession

CASES = json.loads((Path(__file__).parent / "fixtures" / "brand-lookups.json").read_text("utf-8"))["cases"]


def service_returning(body: object) -> BrantaService:
    # Staging, so the logo urls in the fixture are the same origin as the API.
    options = BrantaApiOptions(environment=BrantaEnvironment.Staging)
    session = _FakeSession(_FakeResponse(200, json.dumps(body)))
    client = BrantaClient(default_options=options, session=session)  # type: ignore[arg-type]
    return BrantaService(options, client=client)


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["name"])
async def test_brand_lookup_exposes_the_brand_and_the_parent(case) -> None:
    result = await service_returning(case["response"]).verify(case["uri"])

    assert result.status == VerifyStatus.Match
    assert len(result.payments) == 1
    payment = result.payments[0]
    expected = case["expected"]

    # The brand arrives as the main card, in the same fields as any platform.
    assert payment.platform == expected["platform"]
    assert payment.platform_logo_url == expected["platformLogoUrl"]
    assert payment.platform_logo_light_url == expected["platformLogoLightUrl"]

    parent = expected["parentPlatform"]
    if parent is None:
        assert payment.parent_platform is None
    else:
        assert payment.parent_platform is not None
        assert payment.parent_platform.name == parent["name"]
        assert payment.parent_platform.logo_url == parent["logoUrl"]
        assert payment.parent_platform.logo_light_url == parent["logoLightUrl"]

    # A lookup carries the brand as the platform, never as a separate brand.
    assert payment.brand is None
    assert payment.child_platform is None
    assert len(result.matched_destinations) == 1
    assert result.matched_destinations[0].value == "bc1qgw3dzmhnyvcswc9r0v0z0ajtp8ulm4nuyeahwr"
