import pytest

from swd import CRITERIA
from swd.i18n import LANGUAGES, t
from swd.ui.labels import MEASURES, measure_label, saaty_label


@pytest.mark.parametrize("lang", LANGUAGES)
def test_saaty_label(lang):
    assert saaty_label(1.0, "K1", "K2", lang) == t("pref.equal", lang)
    assert saaty_label(3.0, "K1", "K2", lang) == t("pref.more", lang, code="K1", times=3)
    assert saaty_label(1 / 4, "K1", "K2", lang) == t("pref.more", lang, code="K2", times=4)


def test_saaty_label_texts():
    assert saaty_label(5.0, "K1", "K3", "pl") == "K1 5x ważniejsze"
    assert saaty_label(1 / 7, "K2", "K4", "en") == "K4 7x more important"


def test_measure_label_adds_criterion_unit():
    assert measure_label("K2", "pl") == "K2. Ryzyko obsunięcia [%]"
    assert measure_label("cagr", "en") == t("metric.cagr", "en")


def test_measures_cover_summary_rows():
    assert list(MEASURES) == [*CRITERIA, "cagr", "sharpe", "tax", "commission"]
    assert MEASURES["K2"].scale == 100.0
    assert MEASURES["K1"].decimals == 0
