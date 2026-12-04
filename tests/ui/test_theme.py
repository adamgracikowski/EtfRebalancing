import tomllib
from pathlib import Path

from swd.ui.theme import PALETTE

CONFIG = Path(__file__).resolve().parents[2] / ".streamlit" / "config.toml"


def test_widget_theme_uses_the_chart_palette():
    theme = tomllib.loads(CONFIG.read_text(encoding="utf-8"))["theme"]
    assert theme["primaryColor"] == PALETTE.rules[0]
