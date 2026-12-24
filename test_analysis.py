import numpy as np
import pandas as pd
import pytest

from analysis import BASE, CATEGORIES, METHODS, load, run, to_wide


@pytest.fixture(scope="module")
def data():
    cpi, income = load()
    return cpi, income, run(cpi, income)


def test_growth_matches_official_inflation(data):
    wide = to_wide(data[0])
    ours = (wide.iloc[-1] / wide.iloc[-13] - 1) * 100
    official = pd.read_parquet(BASE + "cpi/cpi_2d_state_inflation.parquet")
    official = official[official["date"] == wide.index[-1]].set_index(
        ["state", "division"])["inflation_yoy"]
    # The published index has one decimal, so allow for rounding
    assert (ours - official.reindex(ours.index)).abs().max() < .15


def test_all_states_and_categories_are_present(data):
    results = data[2]
    assert len(results["states"]) == 16
    assert all(len(v) == len(CATEGORIES) for v in results["index"].values())


def test_missing_month_is_rejected(data):
    cpi = data[0]
    with pytest.raises(ValueError):
        to_wide(cpi[cpi["date"] != "2020-06-01"])


def test_steady_growth_is_forecast_correctly():
    past = pd.DataFrame({"A": 100 * 1.03 ** (np.arange(80) / 12)})
    assert np.isclose(METHODS["Repeat last 12 months"](past)["A"], .03)
    assert np.isclose(METHODS["5-year average growth"](past)["A"], .03)


def test_forecast_uses_the_method_with_the_smallest_error(data):
    f = data[2]["forecast"]
    assert f["best"] == min(f["errors"], key=lambda e: e["mae"])["name"]
    assert all(low < mid < high for low, mid, high in f["states"].values())
