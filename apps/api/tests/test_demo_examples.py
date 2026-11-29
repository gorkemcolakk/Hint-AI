"""Demo sağlayıcısının L4 örnek metinleri: şablonla birleşince kelime tekrarı olmamalı."""

from app.modules.llm_gateway.demo import _ARITHMETIC_EXAMPLES, _EQUATION_EXAMPLES


def test_worked_examples_do_not_repeat_order_words() -> None:
    for problem, step1, step2, _ in _EQUATION_EXAMPLES + _ARITHMETIC_EXAMPLES:
        text = f"Benzer bir örneğe bakalım: {problem}. Önce {step1}. Sonra {step2}.".lower()
        assert "önce önce" not in text and "sonra sonra" not in text


def test_first_step_lowercase_is_turkish() -> None:
    from app.modules.llm_gateway.demo import _lower_first_tr

    assert _lower_first_tr("İşlem önceliğine dikkat et") == "işlem önceliğine dikkat et"
    assert _lower_first_tr("Iki tarafa ekle") == "ıki tarafa ekle"
    assert _lower_first_tr("Her iki taraftan 5 çıkar") == "her iki taraftan 5 çıkar"
