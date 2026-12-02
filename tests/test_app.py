from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from swd.i18n import LANGUAGES, t

APP = Path(__file__).resolve().parents[1] / "app.py"


@pytest.mark.parametrize("lang", LANGUAGES)
def test_app_runs_in_each_language(lang):
    app = AppTest.from_file(str(APP), default_timeout=120)
    app.query_params["lang"] = lang
    app.run()
    assert not app.exception
    assert app.title[0].value == t("app.title", lang)
    assert len(app.dataframe) == 2
