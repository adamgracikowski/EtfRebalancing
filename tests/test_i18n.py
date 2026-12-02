import pytest

from swd import ASSETS, CRITERIA, PROFILES, Rule
from swd.i18n import DEFAULT_LANGUAGE, LANGUAGES, messages, t


def test_default_language_is_polish():
    assert DEFAULT_LANGUAGE == "pl"
    assert t("app.title") == t("app.title", "pl")


def test_languages_have_the_same_keys():
    keys = {lang: set(messages(lang)) for lang in LANGUAGES}
    assert keys["pl"] == keys["en"]


@pytest.mark.parametrize("lang", LANGUAGES)
def test_domain_names_are_translated(lang):
    keys = (
        [f"rule.{code}.name" for code in Rule]
        + [f"rule.{code}.description" for code in Rule]
        + [f"criterion.{code}.name" for code in CRITERIA]
        + [f"criterion.{code}.unit" for code in CRITERIA]
        + [f"asset.{asset}" for asset in ASSETS]
        + [f"profile.{name}" for name in PROFILES]
    )
    for key in keys:
        assert t(key, lang).strip()


def test_placeholders_are_filled():
    assert "data/returns.csv" in t("app.synthetic_data", "en", path="data/returns.csv")


def test_unknown_key_and_language_raise():
    with pytest.raises(KeyError):
        t("no.such.key")
    with pytest.raises(ValueError):
        t("app.title", "de")
