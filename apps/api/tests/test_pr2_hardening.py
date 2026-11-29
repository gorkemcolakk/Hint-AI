"""A5 sertleştirmeleri: atlatılamayan hız sınırı ve kontrolsüz yedek ipucunun engellenmesi."""

import re

import httpx
import pytest

from app.core.config import Settings
from app.core.rate_limit import rate_limiter
from app.main import app
from app.modules.llm_gateway.service import LLMGatewayService
from app.modules.problems.router import get_llm_gateway
from app.modules.tutoring import ladder
from app.modules.tutoring import service as tutoring_service
from app.modules.tutoring.leak import LeakResult
from tests.test_a5_backend import StubTutorProvider, _setup_family


async def test_login_limit_ignores_spoofed_forwarded_for(client: httpx.AsyncClient) -> None:
    rate_limiter.reset()
    body = {"email": "hedef@example.com", "password": "yanlis-parola"}
    for i in range(10):
        resp = await client.post(
            "/v1/auth/login", json=body, headers={"X-Forwarded-For": f"10.0.0.{i}"}
        )
        assert resp.status_code == 401

    # Her denemede farklı bir sahte IP gönderilse de hesap başına sınır devreye girer.
    blocked = await client.post(
        "/v1/auth/login", json=body, headers={"X-Forwarded-For": "10.0.0.99"}
    )
    assert blocked.status_code == 429


async def test_hint_falls_back_to_safe_constant_when_no_candidate_passes(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    app.dependency_overrides[get_llm_gateway] = lambda: LLMGatewayService(StubTutorProvider())
    _, _, child = await _setup_family(client, "yedek-1@example.com")
    created = await client.post(
        "/v1/problems", json={"text": "3x + 5 = 20 ise x kaçtır?"}, headers=child
    )

    # Ne model çıktısı ne de hazır yedek adaylar kontrolden geçebiliyor.
    monkeypatch.setattr(
        tutoring_service, "check_hint", lambda *a, **k: LeakResult(ok=False, reasons=["test"])
    )
    resp = await client.post(f"/v1/problems/{created.json()['id']}/hints", json={}, headers=child)

    assert resp.status_code == 200
    hint = resp.json()["hint"]
    assert hint["text"].startswith(ladder.SAFE_FALLBACK_HINT)
    assert "denklem" not in hint["text"]


def test_safe_fallback_hint_contains_no_numbers() -> None:
    assert not re.search(r"\d", ladder.SAFE_FALLBACK_HINT)


def test_default_model_is_available_to_new_accounts() -> None:
    # M3-6: gemini-2.5-flash yeni hesaplara kapalı.
    assert Settings(_env_file=None).llm_model == "gemini-3.6-flash"
