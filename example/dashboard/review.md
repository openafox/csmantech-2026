# Wafer Yield Dashboard — Self-Review

Initial review walked through `design.md` and `plan.md` item by item.
After delivery, the cross-chart die selection behavior went through
several rounds of in-browser testing and iteration; that section is at
the bottom under "Post-delivery iterations."

App was started with `python app.py`. HTTP 200 returned for `/`,
`/_dash-layout`, and `/_dash-dependencies`. Server log shows no
exceptions during startup or initial render. Interactive behavior has
since been confirmed manually in the browser.

## Built as planned

| Item | Notes |
|---|---|
| `requirements.txt` | dash 4.1.0, dash-bootstrap-components 2.0.4, pandas 3.0.2, plotly 6.7.0, numpy 2.4.4 — pinned to current PyPI latest stable, all installed and version-verified. |
| `server.py` | Singleton `Dash` with `suppress_callback_exceptions=True`, `external_stylesheets=[dbc.themes.BOOTSTRAP]`, `title="Wafer Yield Dashboard"`. |
| `data.py` — `RAW_DF` | CSV loaded once at import, `test_name` lowercased on load. |
| `data.py` — `LOTS`, `WAFERS`, `PARAMETERS` | Sorted lots/wafers, parameters in CSV natural order via `dict.fromkeys`. Verified: `['LOT001','LOT002']`, `['W01'..'W05']`, `['vp','idss','gm','pass_fail']`. |
| `data.py` — `LIMITS`, `PARAM_RANGE` | Per-parameter spec limits (None pair for `pass_fail`) and full-dataset min/max. Verified values via smoke test. |
| `data.py` — `WAFER_CELLS`, `MAX_ROW`, `MAX_COL` | Per-wafer cell membership index; global 51×51 grid bound. Verified ~2053 cells/wafer. |
| `data.py` — `compute_yield` | sum(pass_fail==1)/count per (lot, wafer); returns alphabetical lot_wafer. Verified against the dataset. |
| `data.py` — `compute_stats` | One row per parameter; Tukey outliers; Cpk with `N/A` sentinel for std==0; `None` blanks for pass_fail outliers/Cpk family. Verified. |
| `data.py` — `compute_stats_by_lotwafer` | Long-form (parameter, lot_wafer) rows; columns include `lot_wafer`. Verified. |
| `components/__init__.py` | Re-exports the five factory functions. |
| `components/wafer_yield.py` — line + markers | One Scatter trace, full dataset, lines+markers, marker size 10. Hover format and lasso/click selection verified in browser. |
| `components/wafer_yield.py` — selection styling | `selectedpoints`-driven; selected = blue (`#1f77b4`) size 12, unselected = opacity 0.25. `dragmode='select'`, `clickmode='event+select'`. Click-empty-clears verified. |
| `components/stats_table.py` — formatting | 3 decimals for median/avg/q1/q3/std/cpu/cpl/cpk; integer for count/outliers; passthrough for pass_fail blanks; `N/A` sentinel handled. |
| `components/stats_table.py` — yield stats table | One row per parameter, columns Parameter…Cpk. |
| `components/stats_table.py` — boxplot stats table | Pivoted long→wide; `Parameter` column appears only when ≥2 parameters; alphabetical lot_wafer columns; horizontal+vertical scroll via `style_table` and `fixed_rows`. |
| `components/box_plot.py` — trellis | Vertical subplot stack via `make_subplots(rows=N, cols=1)`. |
| `components/box_plot.py` — boxes + overlay | One `Box` trace per (param, lot_wafer) plus one `Scattergl` overlay per parameter, jittered ±0.18 on a numeric x axis with manual `tickvals`/`ticktext`. Hover and lasso/click selection verified. |
| `components/box_plot.py` — LSL/USL lines | `add_hline` per panel; skipped when `LIMITS[param]` is (None, None) (i.e. pass_fail). |
| `components/box_plot.py` — selection styling | `selectedpoints` on the scatter overlay; selected → blue at full opacity; unselected → opacity 0.10; box trace fill is unaffected. Verified. |
| `components/box_plot.py` — figure height | Grows with parameter count (`260*N + 40`). |
| `components/wafer_maps.py` — grid | `make_subplots(rows=parameters, cols=lot_wafers)` with lot_wafer headers on the top row only; parameter labels as y-axis titles on the leftmost column. |
| `components/wafer_maps.py` — global axis range | `[0.5, MAX_COL+0.5]` × `[MAX_ROW+0.5, 0.5]` (y reversed) on every panel; `scaleanchor` per subplot for square aspect. |
| `components/wafer_maps.py` — Viridis, per-parameter cmin/cmax | `cmin`/`cmax` from `PARAM_RANGE[param]` so colors stay normalized within a row. |
| `components/wafer_maps.py` — off-wafer / absent / present | Off-wafer: no marker. Absent-from-filter: gray `#cccccc`, `hoverinfo='skip'`. Present: colored `Scattergl` with full hover. |
| `components/wafer_maps.py` — selection styling | `selectedpoints`-driven; selected opacity 1.0, unselected 0.15. Verified. |
| `components/wafer_maps.py` — per-die hover | Lot, Wafer, Row, Col, Value. Verified. |
| Cross-chart die selection round-trip | Lassoing in the box plot highlights the same physical dies in the wafer maps and vice versa; outline on the non-source chart is cleared. Verified after the post-delivery iteration described below. |
| Dropdown change clears active die selection | Verified. |
| `layout.py` — heading | `Wafer Yield Dashboard — CS MANTECH Demo`. Browser tab title set in `server.py` via the `title=` kwarg. |
| `layout.py` — dropdowns + Select All | Three `dcc.Dropdown(multi=True, clearable=True)` in `dbc.InputGroup` with a small `dbc.Button` next to each. Defaults: first lot, all wafers, "vp". |
| `layout.py` — top row split | `dbc.Row` with `dbc.Col(width=4)` left (yield + below-yield-stats) and `dbc.Col(width=8)` right (box plot + below-box-plot-stats). |
| `layout.py` — bottom row | `dbc.Row` with full-width wafer-maps `dcc.Graph`. |
| `callbacks.py` — Select All buttons | Three `n_clicks` callbacks set the matching dropdown's value to the full options list. |
| `callbacks.py` — yield selection writer | `selectedData` on yield graph → list of lot_wafer strings (or empty when null). |
| `callbacks.py` — yield stats table | Below-yield stats reads from `yield-selection-store` only; with no selection it shows full-dataset stats, with selection it filters `RAW_DF` by the selected lot_wafers and computes stats across all four parameters. |
| `app.py` — entry point | Imports server + layout + callbacks; sets `app.layout = serve_layout` (callable for fresh state per page load); runs on `127.0.0.1:8050`. |
| Startup smoke test | `python app.py` listens on `:8050`; `/`, `/_dash-layout`, `/_dash-dependencies` all return 200; no tracebacks in the log. |

## Deviated because X

| Item | Reason |
|---|---|
| "Select All" button label | Reads `All` rather than `Select All`. Q7 in the design round was answered "whichever looks better"; chose the short form for compactness but flagged because the spec text used `Select All`. |
| Empty-state figures show "Box Plot — make a selection above" / "Wafer Maps — make a selection above" | Minor enhancement over the spec's "panels show nothing"; a single annotation makes the empty state legible without changing layout proportions. Easy to remove if you'd rather see truly blank panels. |
| Box-plot scatter overlay hover includes Row/Col in addition to Lot/Wafer/Value | The spec required "same identifying fields plus the value"; I added Row/Col since the customdata already carried them and engineers seemed likely to want the position. Additive only. |
| Plotly UI state (zoom, pan) reset on figure rebuilds | No `uirevision` is set; spec didn't require it but in practice users may be surprised when zooming gets undone by a dropdown change. Easy to fix by adding `uirevision="constant"` if it becomes a problem. Note: this concern shrank dramatically after the post-delivery rework — figures now only fully rebuild on dropdown changes, not on selection changes. |
| `die-selection-store` payload shape | Originally a flat list of dies. Now an object with `{"dies": [...], "source": ..., "ts": ...}` — the source and timestamp fields are needed by the bounce-detection logic added during post-delivery iteration. Functionally a superset; consumers were updated accordingly. |
| Diagnostic `print` statements left in `update_die_selection` | Retained intentionally for the talk demo so the audience can see the actual `selectedData` payload shapes Plotly fires. Would be removed in a production version. |

## Post-delivery iterations

The biggest divergence from the original `plan.md` was in `callbacks.py`,
specifically the cross-chart selection wiring. What was delivered:

1. **First delivery (as planned).** A single combined callback
   (`update_main_views`) listened to dropdowns AND to
   `die-selection-store`, rebuilt both figures and the below-box-plot
   stats table on every change, and embedded the current selection's
   `selectedpoints` into the new figures. A separate callback
   (`update_die_selection`) wrote to the store from `selectedData`.

   *Symptom found in browser:* lassoed selections flashed on for ~1
   frame and then disappeared. Cause: rebuilding the figure made
   Plotly emit a synthetic `selectedData=null` event, which fed
   straight back into `update_die_selection` and wiped the store
   that had just been written. Classic callback ricochet.

2. **Second iteration — Patch instead of rebuild.** Split
   `update_main_views` so the figures only fully rebuild on dropdown
   changes (with `die-selection-store` demoted to `State`), and added
   a new `patch_selection_styling` callback that uses `dash.Patch` to
   update only `trace.selectedpoints` on selection changes.

   *Symptom found in browser:* highlights now stuck — but the OLD
   lasso outline on the non-source chart wasn't disappearing, and
   Plotly turned out to be using `layout.selections` as the source of
   truth for which dies are "selected", overriding the patched
   `selectedpoints`. So the cross-chart highlighting was wrong on
   anything that had been lassoed previously.

3. **Third iteration — clear `layout.selections` on the non-source
   chart.** Added a Patch on `layout.selections = []` for the chart
   that didn't originate the gesture.

   *Symptom found in browser:* worse — both selections now disappeared
   on the second cross-chart lasso. The Patch on `layout.selections`
   triggered Plotly to emit a `selectedData` event for that chart,
   which bounced back through `update_die_selection` and wiped the
   store again.

4. **Fourth iteration — `selectionrevision` bump.** Tried using
   Plotly's documented `layout.selectionrevision` field, which is
   supposed to signal "this is a programmatic update, ignore user
   history." Empirically didn't suppress the bounce in plotly 6.7.0.

5. **Fifth iteration — clientside `Plotly.relayout`.** Moved the
   `layout.selections` clearing to a clientside callback using
   `Plotly.relayout()` directly, on the theory that the JS API is
   programmatic-only and won't fire user-event handlers. Didn't
   help; the synthetic event fired anyway.

6. **Sixth iteration — recognize and skip the bounce in
   `update_die_selection`.** Added a timestamp to the store on every
   write, and made `update_die_selection` skip events whose signature
   matched the bounce: `null` payload arriving from a chart that
   wasn't the current `source`, within ~300 ms of the last update.
   *Visually closer, but still broken in some cases.*

7. **Seventh iteration — recognize the empty-points case too.** Added
   diagnostic `print` statements to see what the bounce was actually
   firing as. Turned out Plotly fires it as
   **`{"points": []}`, not `null`**. The bounce-detection branch was
   only catching the null shape, so the empty-points shape sailed
   right past it. Generalized the gate to treat both as "clear" events
   and applied the bounce-signature check to both. Also moved the
   `layout.selections` clearing back to Python `Patch` (since the
   clientside path had no advantage once the bounce was caught
   correctly).

The diagnostic prints from step 7 are intentionally left in
`update_die_selection` for the talk demo; they'd be removed in a
production version.

The bug class — a framework callback firing multiple payload shapes
for what is conceptually the same event — fed back into the parent
prompt template (`prompt_template.md`, item 13) so future ports
enumerate event-shape variants up front and log raw payloads while
developing.

## Final architecture

- `update_die_selection` (server, Python) writes to `die-selection-store`
  on real user gestures. Recognizes and skips the synthetic null/empty
  events Plotly fires immediately after a programmatic
  `layout.selections` clear, by signature: source-chart mismatch +
  arrived within 300 ms of the last update.
- `update_main_views` (server, Python) rebuilds both figures and the
  below-box-plot stats table only when a dropdown changes; reads the
  current selection as `State`.
- `patch_selection_styling` (server, Python, `dash.Patch`) updates
  `trace.selectedpoints` on traces with customdata, and clears
  `layout.selections` on the non-source chart so the stale lasso
  outline goes away.
- `update_yield_selection` and `update_yield_stats` (server, Python)
  drive the below-yield stats table from the yield chart's
  `selectedData`.
- Three small `Select All` button callbacks.
- `die-selection-store` shape: `{"dies": [[lot, wafer, row, col], ...],
  "source": "boxplot-graph" | "wafermaps-graph" | "dropdown",
  "ts": <epoch>}`.
- All Python; no clientside JS.
