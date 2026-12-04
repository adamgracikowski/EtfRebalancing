"""User interface texts in Polish and English, stored in ``swd/locales/<lang>.toml``."""

import tomllib
from functools import cache
from importlib import resources

LANGUAGES: tuple[str, ...] = ("pl", "en")
DEFAULT_LANGUAGE = "pl"
LANGUAGE_NAMES: dict[str, str] = {"pl": "Polski", "en": "English"}
"""Name of each language in that language, for the language switch."""


def _flatten(table: dict, prefix: str = "") -> dict[str, str]:
    flat = {}
    for key, value in table.items():
        name = f"{prefix}{key}"
        if isinstance(value, dict):
            flat.update(_flatten(value, f"{name}."))
        else:
            flat[name] = value
    return flat


@cache
def messages(lang: str) -> dict[str, str]:
    """All texts of a language keyed by dotted names, e.g. ``rule.A1.name``.

    Nested TOML tables become dotted prefixes. Raises ``ValueError`` for an unknown language.
    """
    if lang not in LANGUAGES:
        raise ValueError(f"unknown language {lang!r}, expected one of {LANGUAGES}")
    text = resources.files("swd").joinpath("locales", f"{lang}.toml").read_text(encoding="utf-8")
    return _flatten(tomllib.loads(text))


def t(key: str, lang: str = DEFAULT_LANGUAGE, **values: object) -> str:
    """Text for ``key`` in ``lang``, with ``{name}`` placeholders filled from ``values``.

    Raises ``KeyError`` when the key is missing.
    """
    text = messages(lang)[key]
    return text.format(**values) if values else text
