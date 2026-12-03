"""Öğrencinin yazdığı sayılar: yanlış ara cevap övülmez, doğru ara sonuca "yanlış" denmez."""

import httpx

from app.main import app
from app.modules.llm_gateway.providers import LLMMessage, LLMResponse
from app.modules.llm_gateway.service import LLMGatewayService
from app.modules.problems.router import get_llm_gateway
from app.modules.tutoring import ladder
from app.modules.tutoring.leak import classify_student_numbers
from tests.test_a5_backend import StubTutorProvider, _setup_family

PROBLEM = "3x + 5 = 20 ise x kaçtır?"
STEPS = ["Her iki taraftan 5 çıkar: 3x = 15", "Her iki tarafı 3'e böl"]


def _classify(text: str) -> list[tuple[str, str]]:
    return [
        (value, str(kind))
        for value, kind in classify_student_numbers(
            text, answer="5", steps=STEPS, problem_text=PROBLEM
        )
    ]


def test_classify_student_numbers() -> None:
    assert _classify("15 buldum") == [("15", "intermediate")]
    assert _classify("12") == [("12", "wrong")]
    # Soruda geçen sayılar öğrencinin sonucu sayılmaz (buradaki 5 cevap olsa da soruda da var).
    assert _classify("20'den 5'i çıkardım, 14 kaldı") == [("14", "wrong")]
    assert _classify("anlamadım") == []
    bus = classify_student_numbers(
        "41 mi?",
        answer="41",
        steps=["46 - 13 = 33", "33 + 8 = 41"],
        problem_text="Otobüste 46 yolcu var, 13 kişi indi, 8 kişi bindi.",
    )
    assert bus == [("41", "final")]


def test_hint_request_lists_checked_numbers() -> None:
    request = ladder.build_hint_request(
        problem_text=PROBLEM,
        steps=STEPS,
        final_answer="5",
        level=2,
        age_band="11-13",
        previous_hints=[],
        student_message=None,
        frustrated=False,
        student_answer="12",
        student_numbers=[("12", "wrong")],
    )
    assert "ÖĞRENCİNİN SON CEVAP DENEMESİ: 12" in request
    assert "- 12: yanlış" in request


class RecordingProvider(StubTutorProvider):
    def __init__(self) -> None:
        super().__init__()
        self.hint_requests: list[str] = []

    async def generate(
        self,
        messages: list[LLMMessage],
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 1000,
    ) -> LLMResponse:
        if "ipucu yazarı" in str(messages[0].content):
            self.hint_requests.append(str(messages[-1].content))
        return await super().generate(messages, model, temperature, max_tokens)


async def test_intermediate_attempt_is_not_called_wrong(client: httpx.AsyncClient) -> None:
    app.dependency_overrides[get_llm_gateway] = lambda: LLMGatewayService(StubTutorProvider())
    _, _, child = await _setup_family(client, "ara-sonuc@example.com")
    problem_id = (await client.post("/v1/problems", json={"text": PROBLEM}, headers=child)).json()[
        "id"
    ]
    url = f"/v1/problems/{problem_id}/attempts"

    for _ in range(2):
        resp = await client.post(url, json={"answer": "15"}, headers=child)
        body = resp.json()
        assert body["correct"] is False
        assert body["feedback"] == ladder.INTERMEDIATE_FEEDBACK
        # Doğru ara sonuç ipucu merdivenini yükseltmez.
        assert body["hint"] is None


async def test_escalated_hint_knows_the_wrong_answer(client: httpx.AsyncClient) -> None:
    provider = RecordingProvider()
    app.dependency_overrides[get_llm_gateway] = lambda: LLMGatewayService(provider)
    _, _, child = await _setup_family(client, "yanlis-ara@example.com")
    problem_id = (await client.post("/v1/problems", json={"text": PROBLEM}, headers=child)).json()[
        "id"
    ]
    url = f"/v1/problems/{problem_id}/attempts"

    await client.post(url, json={"answer": "12"}, headers=child)
    escalated = await client.post(url, json={"answer": "12"}, headers=child)

    assert escalated.json()["hint"] is not None
    assert "ÖĞRENCİNİN SON CEVAP DENEMESİ: 12" in provider.hint_requests[-1]
    assert "- 12: yanlış" in provider.hint_requests[-1]
