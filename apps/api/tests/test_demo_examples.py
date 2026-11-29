"""Demo sağlayıcısının L4 örnek metinleri: şablonla birleşince kelime tekrarı olmamalı."""

from app.modules.llm_gateway.demo import _ARITHMETIC_EXAMPLES, _EQUATION_EXAMPLES


def test_worked_examples_do_not_repeat_order_words() -> None:
    for problem, step1, step2, _ in _EQUATION_EXAMPLES + _ARITHMETIC_EXAMPLES:
        text = f"Benzer bir örneğe bakalım: {problem}. Önce {step1}. Sonra {step2}.".lower()
        assert "önce önce" not in text and "sonra sonra" not in text
