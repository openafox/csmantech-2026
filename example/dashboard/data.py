"""
Data loading and business logic for the Wafer Yield Dashboard.

This module is pure (no Dash imports). Loading happens once at import
time so callbacks and components reuse the same DataFrame across
requests. All public computations are pure functions of an input
DataFrame so the module stays test-friendly.
"""

from pathlib import Path
import numpy as np
import pandas as pd

# Design decision: resolve the CSV path relative to this file rather than
# the current working directory. That way the app works whether started
# from the repo root or from inside example/dashboard/.
_CSV_PATH = Path(__file__).parent / "data" / "wafer_data.csv"

# Eager-loaded so dropdown options and color ranges are available the
# moment layout.py imports this module. The dataset is small (~80k rows)
# so the up-front cost is negligible and avoids file-IO inside callbacks.
_raw = pd.read_csv(_CSV_PATH)

# Normalize test_name to lowercase exactly once; everything downstream
# (dropdowns, axis labels, table headers, filtering) operates on lowercase
# strings so we never need to re-case-fold.
_raw["test_name"] = _raw["test_name"].str.lower()

RAW_DF: pd.DataFrame = _raw

# Sorted lot/wafer lists for dropdown options. Alphabetical sort matches
# the lot_wafer x-axis ordering used by every chart.
LOTS = sorted(RAW_DF["lot_id"].unique().tolist())
WAFERS = sorted(RAW_DF["wafer_id"].unique().tolist())

# Parameters in CSV natural order: dict.fromkeys preserves first-seen
# order, giving (vp, idss, gm, pass_fail). Deliberately NOT sorted so
# the default Parameter dropdown selection ("first in natural order")
# matches the first row of the data.
PARAMETERS = list(dict.fromkeys(RAW_DF["test_name"].tolist()))


def _limits_for(param: str):
    """Return (lsl, usl) for a parameter, or (None, None) if unset."""
    rows = RAW_DF.loc[RAW_DF["test_name"] == param, ["lsl", "usl"]].dropna()
    if rows.empty:
        return (None, None)
    return (float(rows.iloc[0]["lsl"]), float(rows.iloc[0]["usl"]))


# Spec limits per parameter, computed once. pass_fail has NaN limits in
# the CSV; we surface (None, None) so callers branch cleanly rather
# than re-checking pd.isna() each time.
LIMITS = {p: _limits_for(p) for p in PARAMETERS}

# Full-dataset min/max per parameter, used by wafer_maps.py to lock the
# color scale per row. Precompute once: rederiving on every callback
# would re-scan the whole DataFrame for no benefit.
PARAM_RANGE = {
    p: (
        float(RAW_DF.loc[RAW_DF["test_name"] == p, "value"].min()),
        float(RAW_DF.loc[RAW_DF["test_name"] == p, "value"].max()),
    )
    for p in PARAMETERS
}

# Cell-membership index: which (row, col) positions actually have a die
# for each (lot, wafer). Used by wafer_maps.py to distinguish "off-wafer"
# cells (never drawn) from "absent from filter" cells (drawn in #cccccc).
# Precomputed because every wafer-map render needs this lookup.
WAFER_CELLS = {
    (lot, wafer): set(zip(g["die_row"].astype(int), g["die_col"].astype(int)))
    for (lot, wafer), g in RAW_DF.groupby(["lot_id", "wafer_id"])
}

# Global axis range for wafer maps. A single fixed range across all
# panels keeps the wafer outlines aligned regardless of which subset
# is filtered, so the visual comparison row-to-row stays meaningful.
MAX_ROW = int(RAW_DF["die_row"].max())
MAX_COL = int(RAW_DF["die_col"].max())


def lot_wafer(lot: str, wafer: str) -> str:
    """
    Return the canonical lot_wafer label, e.g. "LOT001_W01".

    Centralised so every chart, axis label, and table header uses the
    same separator. Callers should never construct this string ad-hoc.
    """
    return f"{lot}_{wafer}"


# --- statistics --------------------------------------------------------

def compute_yield(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute per-wafer yield as a percentage.

    Yield = sum(pass_fail==1) / count(pass_fail) per (lot_id, wafer_id),
    expressed 0..100. We use the pre-computed pass_fail column from the
    CSV rather than recomputing from raw spec limits — the prompt is
    explicit about that and it avoids duplicating the rule.

    Returns: lot_id, wafer_id, lot_wafer, yield_pct, sorted alphabetically
    by lot_wafer so the chart x-axis stays consistent.
    """
    pf = df.loc[df["test_name"] == "pass_fail"]
    if pf.empty:
        return pd.DataFrame(columns=["lot_id", "wafer_id", "lot_wafer", "yield_pct"])
    grouped = (
        pf.groupby(["lot_id", "wafer_id"], as_index=False)
          .agg(passes=("value", "sum"), tested=("value", "count"))
    )
    grouped["yield_pct"] = grouped["passes"] / grouped["tested"] * 100.0
    grouped["lot_wafer"] = (
        grouped["lot_id"].astype(str) + "_" + grouped["wafer_id"].astype(str)
    )
    return (
        grouped.sort_values("lot_wafer")
               .reset_index(drop=True)[["lot_id", "wafer_id", "lot_wafer", "yield_pct"]]
    )


def _tukey_outlier_count(values: pd.Series) -> int:
    """
    Count values outside [Q1 - 1.5*IQR, Q3 + 1.5*IQR].

    Pulled out as a helper so both stats tables share identical math.
    Returns 0 for series of length <2 since IQR is undefined there.
    """
    if values.size < 2:
        return 0
    q1 = values.quantile(0.25)
    q3 = values.quantile(0.75)
    iqr = q3 - q1
    lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    return int(((values < lo) | (values > hi)).sum())


def _cpk_triplet(values: pd.Series, lsl, usl):
    """
    Return (cpu, cpl, cpk) — each a float, the "N/A" sentinel, or None.

    None means "no spec limits for this parameter" (pass_fail) and
    signals the table formatter to render a blank. "N/A" means "spec
    limits exist but std==0", which would otherwise divide by zero.
    """
    if lsl is None or usl is None:
        return (None, None, None)
    mean = values.mean()
    std = values.std(ddof=1) if values.size > 1 else 0.0
    if std == 0 or np.isnan(std):
        return ("N/A", "N/A", "N/A")
    cpu = (usl - mean) / (3 * std)
    cpl = (mean - lsl) / (3 * std)
    return (cpu, cpl, min(cpu, cpl))


def _stats_row(values: pd.Series, parameter: str) -> dict:
    """
    Build one row of summary statistics for a single parameter.

    Shared helper used by both compute_stats and compute_stats_by_lotwafer
    so the metric definitions stay in one place. pass_fail returns None
    for outliers and the Cpk family — the table formatter renders these
    as blank cells per the spec.
    """
    lsl, usl = LIMITS.get(parameter, (None, None))
    cpu, cpl, cpk = _cpk_triplet(values, lsl, usl)
    is_pass_fail = parameter == "pass_fail"
    return {
        "parameter": parameter,
        "count": int(values.size),
        "median": float(values.median()) if values.size else float("nan"),
        "average": float(values.mean()) if values.size else float("nan"),
        "q1": float(values.quantile(0.25)) if values.size else float("nan"),
        "q3": float(values.quantile(0.75)) if values.size else float("nan"),
        "std": float(values.std(ddof=1)) if values.size > 1 else 0.0,
        "outliers": None if is_pass_fail else _tukey_outlier_count(values),
        "cpu": None if is_pass_fail else cpu,
        "cpl": None if is_pass_fail else cpl,
        "cpk": None if is_pass_fail else cpk,
    }


def compute_stats(df: pd.DataFrame, parameters: list[str]) -> pd.DataFrame:
    """
    One stats row per parameter, in the order the caller passes them.

    Drives the table below the Wafer Yield chart. parameters is passed
    in (rather than derived from df) so row order matches caller intent
    — typically PARAMETERS in CSV natural order.
    """
    rows = [
        _stats_row(df.loc[df["test_name"] == p, "value"].dropna(), p)
        for p in parameters
    ]
    return pd.DataFrame(rows)


def compute_stats_by_lotwafer(df: pd.DataFrame, parameters: list[str]) -> pd.DataFrame:
    """
    One stats row per (parameter, lot_wafer) pair, in long form.

    Drives the table below the Box Plot. Returned as long form; the
    table component pivots into the wide column-per-lot_wafer layout.
    Keeping presentation concerns in the component lets this function
    stay simple and reusable.
    """
    columns = ["parameter", "lot_wafer", "count", "median", "average",
               "q1", "q3", "std", "outliers", "cpu", "cpl", "cpk"]
    if df.empty or not parameters:
        return pd.DataFrame(columns=columns)
    unique = (
        df[["lot_id", "wafer_id"]]
        .drop_duplicates()
        .sort_values(["lot_id", "wafer_id"])
    )
    pair_list = list(zip(unique["lot_id"], unique["wafer_id"]))
    rows = []
    for p in parameters:
        for lot, wafer in pair_list:
            values = df.loc[
                (df["test_name"] == p)
                & (df["lot_id"] == lot)
                & (df["wafer_id"] == wafer),
                "value",
            ].dropna()
            row = _stats_row(values, p)
            row["lot_wafer"] = lot_wafer(lot, wafer)
            rows.append(row)
    return pd.DataFrame(rows, columns=columns)
