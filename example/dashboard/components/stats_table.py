"""
Stats summary tables for the Wafer Yield Dashboard.

Two factories live here because the two stats tables share formatting
rules (decimal places, blank handling for pass_fail, "N/A" for std==0)
even though their layouts differ. Keeping them in one module avoids
copy-pasting the formatter.
"""

import numpy as np
from dash import dash_table


# Per-metric formatting policy. "int" forces integer rendering; an int
# value (e.g. 3) means that many decimal places. None means passthrough
# (used for the parameter name column).
_DECIMALS = {
    "parameter": None,
    "count": "int",
    "median": 3,
    "average": 3,
    "q1": 3,
    "q3": 3,
    "std": 3,
    "outliers": "int",
    "cpu": 3,
    "cpl": 3,
    "cpk": 3,
}


def _fmt(value, decimals):
    """
    Format a single stat cell.

    Centralised so the same blank-handling and "N/A" rules apply to both
    tables. Returns "" for None/NaN, "N/A" passthrough for the std==0
    sentinel from data.py, integer string for "int" decimals, and
    f"{:.Nf}" otherwise.
    """
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, float) and np.isnan(value):
        return ""
    if decimals == "int":
        return f"{int(value)}"
    return f"{value:.{decimals}f}"


def make_yield_stats_table(stats_df):
    """
    Build the stats table that lives below the Wafer Yield chart.

    One row per test_name. Columns follow the spec:
    Parameter, Count, Median, Average, Q1, Q3, Std Dev, Outliers,
    Cpu, Cpl, Cpk. pass_fail rows show blanks for outliers/Cpk family
    because data.py returns None for those cells.
    """
    columns = [
        {"name": "Parameter", "id": "parameter"},
        {"name": "Count", "id": "count"},
        {"name": "Median", "id": "median"},
        {"name": "Average", "id": "average"},
        {"name": "Q1", "id": "q1"},
        {"name": "Q3", "id": "q3"},
        {"name": "Std Dev", "id": "std"},
        {"name": "Outliers", "id": "outliers"},
        {"name": "Cpu", "id": "cpu"},
        {"name": "Cpl", "id": "cpl"},
        {"name": "Cpk", "id": "cpk"},
    ]

    # Build rows by formatting each cell against the per-metric policy.
    # iterrows() is slow for large DataFrames but this DF has <=4 rows.
    rows = []
    for _, r in stats_df.iterrows():
        row = {}
        for col in [c["id"] for c in columns]:
            row[col] = r[col] if _DECIMALS[col] is None else _fmt(r[col], _DECIMALS[col])
        rows.append(row)

    return dash_table.DataTable(
        columns=columns,
        data=rows,
        style_table={"overflowX": "auto"},
        style_cell={"textAlign": "right", "padding": "4px 8px",
                    "fontSize": "12px", "fontFamily": "monospace"},
        style_cell_conditional=[
            {"if": {"column_id": "parameter"},
             "textAlign": "left", "fontWeight": "500", "fontFamily": "inherit"},
        ],
        style_header={"fontWeight": "bold", "backgroundColor": "#f0f0f0"},
    )


def make_boxplot_stats_table(stats_long_df, parameters):
    """
    Build the stats table that lives below the Box Plot.

    Columns: Parameter (only when len(parameters)>=2), Metric, then one
    column per visible lot_wafer (alphabetical). Rows: count, median,
    average, q1, q3, std, outliers, cpu, cpl, cpk — repeated per
    parameter when multiple parameters are selected.

    Design decision: pivot manually rather than using DataFrame.pivot,
    because we need to interleave a Metric label column and gracefully
    handle missing (parameter, lot_wafer) combinations.
    """
    metric_ids = ["count", "median", "average", "q1", "q3",
                  "std", "outliers", "cpu", "cpl", "cpk"]
    metric_labels = {
        "count": "Count", "median": "Median", "average": "Average",
        "q1": "Q1", "q3": "Q3", "std": "Std Dev", "outliers": "Outliers",
        "cpu": "Cpu", "cpl": "Cpl", "cpk": "Cpk",
    }

    if stats_long_df.empty or not parameters:
        # Empty-state table: a single Metric column so the layout slot
        # is preserved rather than collapsing visually.
        return dash_table.DataTable(
            columns=[{"name": "Metric", "id": "metric"}],
            data=[],
            style_cell={"padding": "4px 8px", "fontSize": "12px"},
            style_header={"fontWeight": "bold", "backgroundColor": "#f0f0f0"},
        )

    # lot_wafers in alphabetical order so column placement is stable
    # regardless of underlying df ordering.
    lotwafers = sorted(stats_long_df["lot_wafer"].unique())

    # Index by (parameter, lot_wafer) for O(1) lookup during pivot.
    indexed = stats_long_df.set_index(["parameter", "lot_wafer"])

    columns = []
    show_param_col = len(parameters) >= 2
    if show_param_col:
        columns.append({"name": "Parameter", "id": "parameter"})
    columns.append({"name": "Metric", "id": "metric"})
    columns.extend({"name": lw, "id": lw} for lw in lotwafers)

    rows = []
    for p in parameters:
        for m in metric_ids:
            row = {}
            if show_param_col:
                row["parameter"] = p
            row["metric"] = metric_labels[m]
            for lw in lotwafers:
                try:
                    val = indexed.loc[(p, lw), m]
                except KeyError:
                    val = None
                row[lw] = _fmt(val, _DECIMALS[m])
            rows.append(row)

    return dash_table.DataTable(
        columns=columns,
        data=rows,
        style_table={
            "overflowX": "auto",
            "overflowY": "auto",
            "maxHeight": "400px",
        },
        fixed_rows={"headers": True},
        style_cell={"textAlign": "right", "padding": "4px 8px",
                    "fontSize": "12px", "fontFamily": "monospace",
                    "minWidth": "80px"},
        style_cell_conditional=[
            {"if": {"column_id": "parameter"},
             "textAlign": "left", "fontWeight": "500", "fontFamily": "inherit"},
            {"if": {"column_id": "metric"},
             "textAlign": "left", "fontWeight": "500", "fontFamily": "inherit"},
        ],
        style_header={"fontWeight": "bold", "backgroundColor": "#f0f0f0"},
    )
