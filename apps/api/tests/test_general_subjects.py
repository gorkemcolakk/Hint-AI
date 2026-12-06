"""Matematik dışı dersler: kısa/açık uçlu cevap, kelime sızıntısı ve AI cevap değerlendirme."""

import json

import httpx

from app.main import app
from app.modules.llm_gateway.providers import BaseLLMProvider, LLMMessage, LLMResponse
from app.modules.llm_gateway.service import LLMGatewayService
from app.modules.problems.router import get_llm_gateway
from app.modules.tutoring import ladder
from app.modules.tutoring.grade import matches_short_answer, parse_grade
from app.modules.tutoring.leak import answer_terms, check_hint
from tests.test_a5_backend import _setup_family

QUESTION = "Türkiye'nin en yüksek dağı hangisidir?"
SOLVE = json.dumps(
    {
        "grade": 6,
        "subject": "sosyal",
        "answer_type": "short",
        "topic": "Türkiye'nin yer şekilleri",
        "steps": ["Doğu Anadolu'daki volkanik dağları düşün"],
        "final_answer": "Ağrı Dağı",
        "sympy_check": None,
    },
    ensure_ascii=False,
)
JUDGE_OK = '{"leak": false, "reason": "kavram ipucu", "severity": 0}'


class GeneralProvider(BaseLLMProvider):
    """Çözücü, ipucu, yargıç ve değerlendirici çağrılarını sistem prompt'una göre yanıtlar."""

    def __init__(self, hint: str, grade: str) -> None:
        self.hint = hint
        self.grade = grade
        self.grade_calls = 0

    async def generate(
        self,
        messages: list[LLMMessage],
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 1000,
    ) -> LLMResponse:
        self._validate_messages(messages)
        system = str(messages[0].content)
        if "ipucu yazarı" in system:
            content = self.hint
        elif "kalite denetçisi" in system:
            content = JUDGE_OK
        elif "cevap değerlendiricisi" in system:
            self.grade_calls += 1
            content = self.grade
        else:
            content = SOLVE
        return LLMResponse(content=content, input_tokens=20, output_tokens=15, latency_ms=5)


def test_answer_terms_skip_words_in_question() -> None:
    assert answer_terms("Ağrı Dağı", QUESTION) == ["ağrı"]


def test_short_answer_leak_check() -> None:
    def check(hint: str) -> bool:
        return check_hint(
            hint,
            level=2,
            final_answer="Ağrı Dağı",
            steps=[],
            problem_text=QUESTION,
            answer_type="short",
        ).ok

    assert check("Doğu Anadolu'da, volkanik bir dağ düşün.")
    assert not check("Ağrı'nın zirvesi çok yüksektir.")
    assert not check("AĞRI dağını düşün")


def test_open_answer_is_left_to_judge() -> None:
    result = check_hint(
        "Bitkiler güneş ışığını kullanır.",
        level=1,
        final_answer="Fotosentez...",
        steps=[],
        problem_text="Fotosentez nedir?",
        answer_type="open",
    )
    assert result.ok


def test_matches_short_answer_tolerates_case_and_suffix() -> None:
    assert matches_short_answer("ağrı", "Ağrı Dağı", QUESTION)
    assert matches_short_answer("Ağrı Dağı'dır", "Ağrı Dağı", QUESTION)
    assert not matches_short_answer("Erciyes", "Ağrı Dağı", QUESTION)


def test_parse_grade() -> None:
    assert parse_grade('{"verdict": "partial", "feedback": "Yaklaştın"}').verdict == "partial"
    assert parse_grade('{"verdict": "belki"}') is None
    assert parse_grade("json yok") is None


async def _create(client: httpx.AsyncClient, provider: GeneralProvider, email: str):
    app.dependency_overrides[get_llm_gateway] = lambda: LLMGatewayService(provider)
    _, _, child = await _setup_family(client, email)
    created = await client.post("/v1/problems", json={"text": QUESTION}, headers=child)
    return created, child


async def test_general_problem_flow(client: httpx.AsyncClient) -> None:
    provider = GeneralProvider(
        hint="Doğu Anadolu'daki volkanik dağları düşün. Hangisi en yüksek?",
        grade='{"verdict": "wrong", "feedback": "Henüz değil, doğuya bak."}',
    )
    created, child = await _create(client, provider, "genel-1@example.com")
    body = created.json()
    assert body["status"] == "general"
    assert body["answer_type"] == "short"
    assert body["subject"] == "sosyal"
    problem_id = body["id"]

    detail = (await client.get(f"/v1/problems/{problem_id}", headers=child)).json()
    assert detail["max_hint_level"] == 4

    hint = (await client.post(f"/v1/problems/{problem_id}/hints", json={}, headers=child)).json()
    assert "volkanik" in hint["hint"]["text"]
    assert ladder.UNVERIFIED_NOTE not in hint["hint"]["text"]

    wrong = await client.post(
        f"/v1/problems/{problem_id}/attempts", json={"answer": "Erciyes"}, headers=child
    )
    assert wrong.json()["correct"] is False
    assert wrong.json()["feedback"] == "Henüz değil, doğuya bak."

    right = await client.post(
        f"/v1/problems/{problem_id}/attempts", json={"answer": "ağrı dağı"}, headers=child
    )
    assert right.json()["correct"] is True
    # Kelime eşleşmesi yeterli: doğru cevap için değerlendirici modele gidilmez.
    assert provider.grade_calls == 1


async def test_leaking_hint_and_feedback_are_replaced(client: httpx.AsyncClient) -> None:
    provider = GeneralProvider(
        hint="Cevap Ağrı Dağı, zirvesi çok yüksek.",
        grade='{"verdict": "wrong", "feedback": "Doğrusu Ağrı Dağı olacaktı."}',
    )
    created, child = await _create(client, provider, "genel-2@example.com")
    problem_id = created.json()["id"]

    hint = (await client.post(f"/v1/problems/{problem_id}/hints", json={}, headers=child)).json()
    text = hint["hint"]["text"]
    assert "ağrı" not in text.lower()
    # Matematik dışı soruda yedek ipucu "sayıları not et" demez.
    assert "sayı" not in text.lower()

    wrong = await client.post(
        f"/v1/problems/{problem_id}/attempts", json={"answer": "Uludağ"}, headers=child
    )
    feedback = wrong.json()["feedback"]
    assert "ağrı" not in feedback.lower()
    assert feedback.startswith("Henüz tam değil")


def test_clean_hint_keeps_inner_quotes() -> None:
    assert ladder.clean_hint('"Bir dağ düşün."') == "Bir dağ düşün."
    quoted = '"Go" fiili düzensizdir. "Yesterday I ___" cümlesini düşün.'
    assert ladder.clean_hint(quoted) == quoted
