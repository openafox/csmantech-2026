# Wafer Yield Dashboard — Design (Part A)

## 1. Components

| File | Component | Purpose |
|---|---|---|
| `components/wafer_yield.py` | Wafer Yield line chart | Lot+Wafer line with markers across the full dataset; supports hover and lasso/click selection. |
| `components/stats_table.py` | Stats Summary Tables (×2) | Reusable `dash_table.DataTable` factory: (a) row-per-parameter table below yield; (b) column-per-lot_wafer table below box plot. |
| `components/box_plot.py` | Trellised Box Plot | One subplot row per selected parameter, single column. Per panel: an orange `Box` trace (no internal points) plus an overlay jittered `Scattergl` of every die for selection; horizontal LSL/USL lines per panel except for the `pass_fail` panel. |
| `components/wafer_maps.py` | Trellised Wafer Maps | Grid of `Scattergl` panels (rows = parameter, cols = lot_wafer); each die is one marker; off-wafer cells are not drawn; absent-from-filter cells are `#cccccc`; selection dims non-selected die. |
| `data.py` | Data + business logic | CSV load, lowercase test_name normalization, yield computation, Cpk/Cpu/Cpl, Tukey outlier counts, lot_wafer label helper, wafer-cell membership index, parameter→(LSL,USL) lookup. |
| `layout.py` | Page layout | `dbc.Container`; top row = left selection+yield+below-yield-stats / right box plot+below-box-plot-stats; bottom row = wafer maps full-width; one `dcc.Store` for the shared cross-chart die selection, one for the yield-chart wafer selection. |
| `callbacks.py` | All callbacks | Dropdown→figure callbacks; yield-selection→below-yield-stats callback; box-plot ↔ wafer-maps die-selection round-trip; dropdown-change-clears-die-selection. |
| `server.py`, `app.py` | App scaffolding | Singleton Dash instance; entry point that imports layout + callbacks and runs the server on port 8050. |

## 2. Interactive Behaviors

### Selection panel
1. Three multi-select dropdowns (Lot ID, Wafer ID, Parameter), each with a "Select All" button immediately to its right.
2. Defaults on first load: Lot = first lot alphabetically (LOT001); Wafer = all five wafers; Parameter = "vp" (first in CSV natural order).
3. Any dropdown change clears the cross-chart die-selection store.
4. Empty dropdown (zero items) → box plot, wafer maps, and below-box-plot stats render as empty figures / empty table; the wafer-yield chart and below-yield stats are unaffected.

### Wafer Yield chart
5. Line with visible markers; one marker per (lot_id, wafer_id); always shows the full dataset (never filtered by dropdowns).
6. Hover tooltip: `Lot: …`, `Wafer: …`, `Yield: 83.24%` (two decimal places).
7. Single-click marker selects that wafer; lasso/box-select selects multiple wafers (replace semantics; ctrl/shift unions).
8. Clicking empty chart space clears the wafer selection. Double-click retains Plotly's default autoscale behavior.
9. Selecting wafers updates the below-yield stats table; with nothing selected the table shows full-dataset stats.

### Stats Summary Table (below Wafer Yield)
10. One row per `test_name` in CSV natural order (vp, idss, gm, pass_fail).
11. Columns: Parameter, count, median, average, q1, q3, std dev, outliers, cpu, cpl, cpk.
12. The `pass_fail` row has cpu, cpl, cpk, and outliers blank; if any std == 0 the Cpk-family cells become "N/A".
13. Hover-only; no row interaction.
14. Scope: rows from the selected wafers across **all four parameters** (the table is dropdown-independent and yield-selection-driven only).

### Box Plot
15. Trellised vertically: one subplot row per selected parameter, shared single column.
16. Per panel: orange `Box` trace per lot_wafer (boxes do not change color on selection) + overlay `Scattergl` of every die (this is the selection layer, rendered with small x-jitter and `marker.opacity≈0.4`).
17. Per panel: horizontal LSL and USL reference lines (skipped only for the `pass_fail` panel).
18. Hover over a box: `Lot`, `Wafer`, `Median`, `Q1`, `Q3`, `Min`, `Max`. Hover over a scatter point: same identifying fields plus the value.
19. Lasso/box-select on the scatter overlay selects individual die. Single-click toggles one die. Lasso replaces; ctrl/shift unions.
20. Selected scatter points turn blue (`#1f77b4`); non-selected stay the panel's parameter color; box fills never change.
21. Click on empty space clears the die selection (same store as wafer maps).

### Wafer Maps
22. Grid of panels: rows = selected parameters, columns = selected lot_wafers; ordered alphabetically on both axes.
23. Each panel is a `Scattergl` trace, one marker per die at (die_col, die_row); y-axis reversed so row 1 is at the top.
24. Axis range fixed globally to `(1 … max(die_row))` and `(1 … max(die_col))` over the entire dataset, so panel outlines align across the grid.
25. Color: continuous Viridis gradient, normalized per parameter (per row) using min/max from the full dataset for that parameter.
26. Off-wafer positions (no die anywhere in the dataset for that lot/wafer at that grid cell): no marker drawn — page background shows through.
27. Inside-wafer positions absent from the current filter: marker drawn in `#cccccc`, no hover tooltip.
28. Hover on a real die: `Lot`, `Wafer`, `Row`, `Col`, `Value`.
29. Lasso/box-select selects die. Single-click toggles one die. Lasso replaces, ctrl/shift unions. Click empty clears selection.
30. When selection is non-empty: selected die render at full opacity; non-selected die render at `opacity=0.15` keeping their color.

### Stats Summary Table (below Box Plot)
31. Columns: `Parameter` (only when ≥2 parameters selected), then one column per visible lot_wafer (alphabetical), with metric labels in a left-most "metric" column.
32. Rows: count, median, average, q1, q3, std dev, outliers, cpu, cpl, cpk — repeated per parameter when multiple parameters are selected; rows grouped by parameter.
33. Filtered by the three dropdowns only; never affected by yield-chart, box-plot, or wafer-map selections.
34. The `pass_fail` rows have cpu, cpl, cpk, and outliers blank; std == 0 → Cpk-family cells "N/A".
35. Horizontal + vertical scroll inside the table container.

### Cross-chart linking
36. The box plot and wafer maps share a single `dcc.Store` whose payload is a list of `(lot_id, wafer_id, die_row, die_col)` tuples. **Parameter is not part of the key** — selecting die in any box-plot panel highlights those same physical die across every wafer-map panel, and vice versa.
37. The yield chart's wafer selection lives in its own separate `dcc.Store` (drives the below-yield stats only).
38. `pass_fail` rows in both stats tables show blanks for `outliers`, `cpu`, `cpl`, `cpk`.

## 3. Known Unknowns (resolved)

- **Yield-chart clear gesture**: clicking empty space clears the wafer selection; double-click keeps Plotly's autoscale.
- **Below-yield stats scope**: rows from the selected wafers across all four parameters.
- **Below-box-plot column order**: simple alphabetical sort of the lot_wafer strings.
- **Box-plot scatter overlay**: jittered semi-transparent points behind the boxes for selectability.
- **Outliers for `pass_fail`**: blank cell, same as the Cpk family.

## 4. Remaining Assumptions

- **Lot_wafer label format**: underscore-joined, `LOT001_W01`. Used everywhere a combined label is needed.
- **Color choices**: Viridis for all wafer maps; orange (`#f4a261`) box fill in the box plot; selected scatter points in the box plot turn blue (`#1f77b4`).
- **Layout proportions**: top row split ~33/67 (selection+yield on left, box plot on right); wafer-map row full-width below; total page height grows with the number of selected parameters (page scroll only, no internal scroll inside the figures).
- **Wafer-yield x-axis**: categorical, alphabetical sort of lot_wafer strings.
- **LSL/USL lookup**: one (LSL, USL) pair per parameter, taken as the first non-null pair found in the data; assumed constant per parameter (verified by spot-checking the CSV).
- **Performance**: ~82k CSV rows. Use `Scattergl` for the box-plot overlay and wafer maps to keep ~80k worst-case markers responsive.
- **Test name normalization**: lowercase applied once at load time; everything downstream uses lowercase.
- **Empty-figure rendering**: when dropdowns have zero selections, render a Figure with a single annotation ("No data — make a selection above") instead of a blank canvas.
