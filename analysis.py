"""Compare how fast prices rise across Malaysian states, and whether incomes kept up."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

BASE = "https://storage.dosm.gov.my/"
CPI_URL = BASE + "cpi/cpi_2d_state.parquet"
INCOME_URL = BASE + "hies/hies_state.parquet"

# Short names for the 13 official CPI divisions
CATEGORIES = {
    "overall": "All items", "01": "Food and drinks", "02": "Alcohol and tobacco",
    "03": "Clothing and footwear", "04": "Housing and utilities", "05": "Furnishings and upkeep",
    "06": "Health", "07": "Transport", "08": "Phone and internet", "09": "Recreation and culture",
    "10": "Education", "11": "Eating out and hotels", "12": "Insurance and finance",
    "13": "Personal care and other",
}
HORIZON = 12


def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    cpi = pd.read_parquet(CPI_URL)
    income = pd.read_parquet(INCOME_URL)
    income["year"] = pd.to_datetime(income["date"]).dt.year
    return cpi, income


def to_wide(cpi: pd.DataFrame) -> pd.DataFrame:
    """One row per month, one column per (state, division)."""
    wide = cpi.pivot(index="date", columns=["state", "division"], values="index").sort_index()
    expected = pd.date_range(wide.index[0], wide.index[-1], freq="MS")
    if not wide.index.equals(expected) or wide.isna().any().any():
        raise ValueError("The CPI file has missing months or values")
    return wide


# Each method looks only at the past and returns the expected 12-month growth
METHODS = {
    "No change": lambda past: past.iloc[-1] * 0,
    "Repeat last 12 months": lambda past: past.iloc[-1] / past.iloc[-13] - 1,
    "5-year average growth": lambda past: (past.iloc[-1] / past.iloc[-61]) ** (12 / 60) - 1,
}


def forecast(overall: pd.DataFrame) -> dict:
    """Pick the method with the lowest error over every past month, then look ahead 12 months."""
    origins = range(60, len(overall) - HORIZON)
    errors = {}
    for name, growth in METHODS.items():
        errors[name] = pd.DataFrame(
            [overall.iloc[t + HORIZON] / overall.iloc[t] - 1 - growth(overall.iloc[:t + 1])
             for t in origins])
    mae = {n: float(e.abs().stack().mean()) * 100 for n, e in errors.items()}
    best = min(mae, key=mae.get)
    growth = METHODS[best](overall)
    low, high = errors[best].quantile(.1), errors[best].quantile(.9)
    return {
        "best": best,
        "errors": [{"name": n, "mae": round(v, 2)} for n, v in mae.items()],
        "tests": len(origins),
        "states": {s: [round(float(v) * 100, 1) for v in
                       (growth[s] + low[s], growth[s], growth[s] + high[s])] for s in overall},
    }


def income_vs_prices(income: pd.DataFrame, overall: pd.DataFrame) -> dict:
    first, last = int(income["year"].min()), int(income["year"].max())
    median = income.pivot(index="state", columns="year", values="income_median")
    yearly = overall.groupby(overall.index.year).mean()
    rows = []
    for state in overall:
        pay = median.loc[state, last] / median.loc[state, first] - 1
        prices = yearly.loc[last, state] / yearly.loc[first, state] - 1
        rows.append({"state": state, "from": int(median.loc[state, first]),
                     "to": int(median.loc[state, last]), "income": round(pay * 100, 1),
                     "prices": round(prices * 100, 1),
                     "real": round(((1 + pay) / (1 + prices) - 1) * 100, 1)})
    return {"first": first, "last": last, "rows": sorted(rows, key=lambda r: -r["real"])}


def run(cpi: pd.DataFrame, income: pd.DataFrame) -> dict:
    wide = to_wide(cpi)
    states = sorted(wide.columns.get_level_values("state").unique())
    overall = wide.xs("overall", axis=1, level="division")[states]
    return {
        "start": wide.index[0].strftime("%Y-%m"),
        "end": wide.index[-1].strftime("%Y-%m"),
        "states": states,
        "categories": list(CATEGORIES.values()),
        "index": {s: [np.round(wide[(s, d)], 1).tolist() for d in CATEGORIES] for s in states},
        "forecast": forecast(overall),
        "income": income_vs_prices(income, overall),
    }


def main() -> None:
    results = run(*load())
    template = Path("dashboard.html").read_text(encoding="utf-8")
    Path("site").mkdir(exist_ok=True)
    Path("site/index.html").write_text(
        template.replace("__DATA__", json.dumps(results, separators=(",", ":"))), encoding="utf-8")
    print("Data to", results["end"], results["forecast"]["errors"])


if __name__ == "__main__":
    main()
