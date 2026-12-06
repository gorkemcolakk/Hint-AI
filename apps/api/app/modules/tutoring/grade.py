"""Matematik dışı derslerde öğrencinin cevabını değerlendirme.

Kısa cevapta önce kelime eşleşmesi denenir (ücretsiz, kesin). Eşleşmezse ya da cevap açık
uçluysa çözücü modeli (LLM_SOLVER_MODEL) değerlendirir. Modelin geri bildirimi çocuğa
gitmeden sızıntı ve çıktı güvenliği kontrolünden geçer; geçmezse sabit metin verilir.
"""

import json
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.llm_gateway.service import LLMGatewayService
from app.modules.safety.output import check_output
from app.modules.tutoring.leak import _WORD, _turkish_lower, answer_terms, check_hint
from app.prompts import load_prompt

GRADE_PROMPT = "grade_v1"
GRADE_MAX_TOKENS = 4000

Verdict = Literal["correct", "partial", "wrong"]

DEFAULT_FEEDBACK: dict[Verdict, str] = {
    "correct": "Harika! Doğru cevabı kendin buldun.",
    "partial": "Doğru yoldasın ama cevabında eksik bir parça var. Soruyu bir kez daha düşün.",
    "wrong": "Henüz tam değil. Soruyu bir kez daha oku ve ipuçlarını düşün.",
}


@dataclass(frozen=True)
class GradeResult:
    verdict: Verdict
    feedback: str


def matches_short_answer(student: str, answer: str, problem_text: str) -> bool:
    """Kısa cevabın soruda geçmeyen tüm kelime kökleri öğrencinin cevabında varsa doğrudur."""
    terms = answer_terms(answer, problem_text)
    if not terms:
        return False
    words = _WORD.findall(_turkish_lower(student))
    return all(any(word.startswith(term) for word in words) for term in terms)


def build_grade_request(
    *,
    subject: str | None,
    answer_type: str,
    problem_text: str,
    final_answer: str,
    steps: Sequence[str],
    student_answer: str,
) -> str:
    return "\n".join(
        [
            f"DERS: {subject or 'diğer'} · CEVAP TÜRÜ: {answer_type}",
            f"SORU: {problem_text}",
            f"GİZLİ CEVAP: {final_answer}",
            "GİZLİ ÇÖZÜM ADIMLARI:",
            *(f"- {step}" for step in steps),
            f"ÖĞRENCİNİN CEVABI: {student_answer}",
        ]
    )


def parse_grade(content: str) -> GradeResult | None:
    text = content.strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        return None
    try:
        data = json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None
    verdict = data.get("verdict")
    if verdict not in ("correct", "partial", "wrong"):
        return None
    feedback = str(data.get("feedback") or "").strip()[:400]
    return GradeResult(verdict, feedback)


async def grade_answer(
    gateway: LLMGatewayService,
    db: AsyncSession,
    *,
    child_id: uuid.UUID,
    subject: str | None,
    answer_type: str,
    problem_text: str,
    final_answer: str,
    steps: Sequence[str],
    student_answer: str,
) -> GradeResult | None:
    """Cevabı değerlendirir; model yanıt vermezse None (çağıran 'kontrol edilemedi' der)."""
    if answer_type == "short" and matches_short_answer(student_answer, final_answer, problem_text):
        return GradeResult("correct", DEFAULT_FEEDBACK["correct"])

    request = build_grade_request(
        subject=subject,
        answer_type=answer_type,
        problem_text=problem_text,
        final_answer=final_answer,
        steps=steps,
        student_answer=student_answer,
    )
    result = await gateway.complete(
        prompt=request,
        purpose="grade",
        system_prompt=load_prompt(GRADE_PROMPT),
        prompt_version=GRADE_PROMPT,
        child_id=child_id,
        db=db,
        model_override=settings.llm_solver_model.strip() or None,
        temperature=0.0,
        max_tokens=GRADE_MAX_TOKENS,
    )
    grade = parse_grade(result.content)
    if grade is None:
        return None
    feedback = grade.feedback
    if grade.verdict != "correct":
        leak = check_hint(
            feedback,
            level=2,
            final_answer=final_answer,
            steps=steps,
            problem_text=problem_text,
            answer_type=answer_type,
        )
        if not leak.ok or check_output(feedback) or not feedback:
            feedback = DEFAULT_FEEDBACK[grade.verdict]
    elif not feedback or check_output(feedback):
        feedback = DEFAULT_FEEDBACK["correct"]
    return GradeResult(grade.verdict, feedback)
