from swd.ui.formatting import format_number, number_texts, separators, vega_number


def test_format_number_follows_language():
    assert format_number(781101.4, 0, "pl") == "781 101"
    assert format_number(781101.4, 0, "en") == "781,101"
    assert format_number(0.2094, 3, "pl") == "0,209"
    assert format_number(1234.5, 1, "en") == "1,234.5"


def test_separators():
    assert separators("pl") == (",", " ")
    assert separators("en") == (".", ",")


def test_vega_number_replaces_separators_only_in_polish():
    assert vega_number("datum.label", "en") == "datum.label"
    assert vega_number("datum.label", "pl") == (
        "replace(replace(datum.label, /,/g, ' '), /[.]/g, ',')"
    )


def test_number_texts_build_format_expressions():
    texts = number_texts("en", year_text="year:.2f", value_text="p50:,.0f")
    assert texts == {
        "year_text": "format(datum['year'], '.2f')",
        "value_text": "format(datum['p50'], ',.0f')",
    }
