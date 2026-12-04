import pandas as pd
import pytest


@pytest.fixture
def criteria_table() -> pd.DataFrame:
    """Criteria K1-K4 of rules A0-A3 as they enter the ranking."""
    return pd.DataFrame(
        {
            "K1": [781_101.4, 727_119.0, 750_000.0, 760_000.0],
            "K2": [0.209, 0.207, 0.25, 0.30],
            "K3": [0.098, 0.009, 0.03, 0.05],
            "K4": [1.0, 3.2, 1.5, 1.1],
        },
        index=["A0", "A1", "A2", "A3"],
    )
