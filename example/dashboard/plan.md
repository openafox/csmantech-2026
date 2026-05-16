# Wafer Yield Dashboard — Plan (Part B)

## 5. Information Still Missing

Two items committed to during the build:

- **Python version target**: 3.11+. Verified via `python --version` before the venv is created.
- **Venv location**: `example/dashboard/.venv` so the app and its dependencies live in one folder. Not added to git.

## 6. Implementation Plan

### Build order

| # | File | Why this position |
|---|---|---|
| 0 | (env setup) | Create `example/dashboard/.venv`, activate it. **No code written yet.** |
| 1 | `requirements.txt` | Pin packages first so versions are known. After delivery: `pip install -r requirements.txt`, then verify each installed version with `python -c "import <pkg>; print(<pkg>.__version__)"`. Consult current Plotly/Dash docs only if installed APIs differ from what we expect. |
| 2 | `server.py` | Singleton `app` and `server`. Tiny but must come first because every other module imports from it. |
| 3 | `data.py` | Pure-function business logic; no Dash imports. Has to exist before any component can compute its inputs. |
| 4 | `components/__init__.py` | Empty placeholder re-export file; written now so subsequent component files can be imported as `from components import wafer_yield`. Will be filled in incrementally as each component is written. |
| 5 | `components/wafer_yield.py` | Simplest component: one figure, no selection wiring inside the file (selection is handled in `callbacks.py`). |
| 6 | `components/stats_table.py` | Two factory functions — one for the row-per-parameter layout (below yield), one for the column-per-lot_wafer layout (below box plot). |
| 7 | `components/box_plot.py` | Trellised figure builder: one subplot row per parameter, box trace + jittered scatter overlay + LSL/USL shapes. Returns a Figure given (df_filtered, parameters, selected_dies). |
| 8 | `components/wafer_maps.py` | Trellised figure builder: rows = parameter, cols = lot_wafer. Per-panel logic for off-wafer cells, absent-from-filter cells, color normalization, dimming. |
| 9 | `layout.py` | Imports component initial states + dropdown options from `data.py`; defines the `dbc.Container` skeleton and the two `dcc.Store` components. |
| 10 | `callbacks.py` | Wires everything: dropdown changes → component figures; yield selection → below-yield stats; box-plot selectedData → die-selection store; wafer-maps selectedData → die-selection store; die-selection store → re-render box plot + wafer maps; dropdown changes also clear the die-selection store. |
| 11 | `app.py` | Imports `layout` and `callbacks`, sets `app.layout` and `app.title`, calls `app.run()` on port 8050. |

### File responsibilities

- **`requirements.txt`** — `dash`, `dash-bootstrap-components`, `pandas`, `plotly`, `numpy`. All pinned to current PyPI latest stable (looked up at delivery time).
- **`server.py`** — exactly: `from dash import Dash; import dash_bootstrap_components as dbc; app = Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP], suppress_callback_exceptions=True); server = app.server`.
- **`data.py`** — Loads CSV once at import time into `RAW_DF`; provides:
  - `RAW_DF`, `LOTS`, `WAFERS`, `PARAMETERS` (lowercased natural order)
  - `LIMITS[parameter] = (lsl, usl)`, `PARAM_RANGE[parameter] = (vmin, vmax)`
  - `WAFER_CELLS[(lot, wafer)] = set of (row, col)` (every cell with a die anywhere in the data for that wafer)
  - `MAX_ROW`, `MAX_COL`
  - `lot_wafer(lot, wafer) -> "LOT001_W01"`
  - `compute_yield(df) -> DataFrame[lot, wafer, yield_pct]`
  - `compute_stats(df, parameters) -> DataFrame[parameter, count, median, average, q1, q3, std, outliers, cpu, cpl, cpk]` (Tukey, Cpk with N/A guard, blanks for `pass_fail` outliers/Cpk family)
  - `compute_stats_by_lotwafer(df, parameters) -> DataFrame[parameter, lot_wafer, metric, value]` (long form for the below-box-plot table)
- **`components/wafer_yield.py`** — `make_wafer_yield_figure(yield_df, selected_lotwafers) -> Figure`. One Scattergl line+marker trace, custom hovertemplate, `dragmode='select'`, `selectedpoints` set when a selection exists.
- **`components/stats_table.py`** —
  - `make_yield_stats_table(stats_df) -> dash_table.DataTable` (rows = test_name)
  - `make_boxplot_stats_table(stats_long_df, parameters) -> dash_table.DataTable` (columns = lot_wafer; Parameter column appears only when len(parameters) ≥ 2; horizontal+vertical scroll via `style_table` and `fixed_rows`)
- **`components/box_plot.py`** — `make_box_plot_figure(df_filtered, parameters, selected_dies) -> Figure`. Uses `plotly.subplots.make_subplots(rows=len(parameters), cols=1, shared_xaxes=False)`. For each parameter row: orange Box trace + jittered Scattergl overlay (the latter holds `customdata=[(lot, wafer, row, col)]` so callbacks can map selectedPoints back to die identifiers); LSL/USL drawn via `add_hline` (skipped for `pass_fail`).
- **`components/wafer_maps.py`** — `make_wafer_maps_figure(df_filtered, parameters, lotwafers, selected_dies) -> Figure`. Subplots `rows=len(parameters), cols=len(lotwafers)`. Per panel: build the cell set; markers for filter-present die (colored, in selection → opacity rule), markers for absent-from-filter die (`#cccccc`, no hover); off-wafer cells contribute no marker. `customdata=[(lot, wafer, row, col)]` on each marker. Y-axis reversed; both axes locked to `[1, MAX_COL]` / `[1, MAX_ROW]`.
- **`layout.py`** — `dbc.Container(fluid=True)` with: `H1` heading; row of three `dcc.Dropdown` + `Button("Select All")` pairs; a top row split (`dbc.Col` 4/8) — left col stacks yield graph + below-yield-stats table, right col stacks box-plot graph + below-box-plot-stats table; full-width row for the wafer-maps graph; two `dcc.Store`s (`yield-selection-store`, `die-selection-store`).
- **`callbacks.py`** —
  - 3× "Select All" button → set dropdown value to all options
  - dropdown change → reset `die-selection-store` to `[]`
  - dropdowns + die-selection-store → box-plot figure + wafer-maps figure + below-box-plot stats table (single multi-output callback, since they share filtered data)
  - yield-selection-store → below-yield stats table
  - yield graph `selectedData`/`clickData` → yield-selection-store (with empty-click clearing)
  - box-plot `selectedData`/`clickData` → die-selection-store
  - wafer-maps `selectedData`/`clickData` → die-selection-store
  - The two die-selection writers will use `dash.callback_context` to figure out which graph fired and merge / replace / toggle accordingly. Single combined callback to avoid race conditions.
- **`app.py`** — sets `app.title = "Wafer Yield Dashboard"`, attaches the layout, registers callbacks, runs `app.run(host="127.0.0.1", port=8050, debug=False)`.
