"""
All Dash callbacks for the Wafer Yield Dashboard.

Wiring at a glance:

  Select-All buttons           → set their dropdown's value to all options
  dropdowns + box-plot         → die-selection-store (cleared on dropdown
       + wafer-maps selectedData    change; replaced by selectedData payload
                                    on chart selection)
  dropdowns                    → box-plot figure
                               + wafer-maps figure
                               + below-box-plot stats table
                                 (full rebuild; reads die-selection as State)
  die-selection-store          → box-plot figure (Patch)
                               + wafer-maps figure (Patch)
                                 (selection-only update; avoids the figure
                                  rebuild that flashes the selection — see
                                  patch_selection_styling for details)
  yield-graph selectedData     → yield-selection-store
  yield-selection-store        → below-yield stats table
"""

import time

from dash import Input, Output, State, Patch, callback, ctx
from dash.exceptions import PreventUpdate

import data
from server import app  # noqa: F401  imports app to bind callbacks to it
from components import (
    make_yield_stats_table,
    make_boxplot_stats_table,
    make_box_plot_figure,
    make_wafer_maps_figure,
)


# --- Select All buttons ----------------------------------------------
# Three near-identical tiny callbacks rather than one factory; the
# repetition is small and keeps each callback's intent obvious in the
# Dash debugger.

@callback(
    Output("lot-dropdown", "value"),
    Input("lot-select-all", "n_clicks"),
    prevent_initial_call=True,
)
def select_all_lots(_n_clicks):
    """Set the Lot ID dropdown to every available lot."""
    return list(data.LOTS)


@callback(
    Output("wafer-dropdown", "value"),
    Input("wafer-select-all", "n_clicks"),
    prevent_initial_call=True,
)
def select_all_wafers(_n_clicks):
    """Set the Wafer ID dropdown to every available wafer."""
    return list(data.WAFERS)


@callback(
    Output("param-dropdown", "value"),
    Input("param-select-all", "n_clicks"),
    prevent_initial_call=True,
)
def select_all_params(_n_clicks):
    """Set the Parameter dropdown to every available parameter."""
    return list(data.PARAMETERS)


# --- Die selection store ---------------------------------------------
# Single callback owns every write to the store so we don't need
# allow_duplicate=True. Two write paths feed in:
#   - Dropdown changes clear the store (per spec).
#   - selectedData on the box plot or wafer maps replaces it.

@callback(
    Output("die-selection-store", "data"),
    Input("boxplot-graph", "selectedData"),
    Input("wafermaps-graph", "selectedData"),
    Input("lot-dropdown", "value"),
    Input("wafer-dropdown", "value"),
    Input("param-dropdown", "value"),
    State("die-selection-store", "data"),
    prevent_initial_call=True,
)
def update_die_selection(bp_sel, wm_sel, _lots, _wafers, _params, current_store):
    """
    Compute the new die-selection-store payload.

    Store shape: {"dies": [[lot, wafer, row, col], ...], "source":
    "boxplot-graph" | "wafermaps-graph" | "dropdown", "ts": <epoch>}.

    The "source" + "ts" fields together let us recognize and skip the
    synthetic `selectedData=null` events Plotly fires after our
    clientside `Plotly.relayout({selections: []})` clears the
    non-source chart's lasso outline. The signature of that bounce:
        - sel is None (it's a deselect)
        - it's coming from a chart that ISN'T the current source
        - it arrives within ~300ms of our last selection update
    Any null matching all three is preserved-state (PreventUpdate);
    everything else (real lassoes, real click-empty on either chart
    after the dead window, dropdown changes) is processed normally.

    Dropdown changes always clear the selection.
    """
    triggered = ctx.triggered_id

    # Any dropdown change wipes the selection — the new filter set may
    # not even include the previously-selected die.
    if triggered in ("lot-dropdown", "wafer-dropdown", "param-dropdown"):
        return {"dies": [], "source": "dropdown", "ts": time.time()}

    sel = bp_sel if triggered == "boxplot-graph" else wm_sel
    current_store = current_store or {}
    current_source = current_store.get("source")
    current_dies = current_store.get("dies") or []
    last_ts = current_store.get("ts") or 0
    elapsed = time.time() - last_ts

    # Both `selectedData=None` and `selectedData={points: []}` are
    # "clear" events as far as we're concerned. Plotly fires the
    # latter when our patch_selection_styling clears layout.selections
    # via Patch (the synthetic null path is the former). We want the
    # bounce-detection check to apply to both.
    points = sel.get("points") if sel else None
    is_clear = not points

    if is_clear:
        # Bounce signature: a "clear" event coming from a chart that
        # didn't originate the latest update, AND arriving within
        # ~300ms of that update. Almost certainly the synthetic
        # event Plotly fires after we cleared layout.selections on
        # the non-source chart. Preserve state by not overwriting.
        # Real user click-empty / empty-lasso on the non-source chart
        # > 300ms later still falls through to the clear below.
        if current_dies and triggered != current_source and elapsed < 0.3:
            raise PreventUpdate
        return {"dies": [], "source": triggered, "ts": time.time()}

    # Pull (lot, wafer, row, col) out of customdata for each selected
    # point. Anything malformed is skipped silently — better than
    # crashing the callback over a stray point shape.
    die_set = set()
    for p in points:
        cd = p.get("customdata")
        if cd is None or len(cd) < 4:
            continue
        die_set.add((cd[0], cd[1], int(cd[2]), int(cd[3])))

    return {"dies": [list(d) for d in die_set], "source": triggered, "ts": time.time()}


# --- Full rebuild on dropdown change only ---------------------------
# die-selection-store comes in as State so a selection change does NOT
# trigger this callback. Selection updates are handled below by
# patch_selection_styling, which uses Patch to avoid rebuilding the
# whole figure.

@callback(
    Output("boxplot-graph", "figure"),
    Output("wafermaps-graph", "figure"),
    Output("boxplot-stats-container", "children"),
    Input("lot-dropdown", "value"),
    Input("wafer-dropdown", "value"),
    Input("param-dropdown", "value"),
    State("die-selection-store", "data"),
)
def update_main_views(lots, wafers, params, store_data):
    """
    Rebuild the box plot, wafer maps, and below-box-plot stats table on
    dropdown changes.

    Combined into one callback because all three outputs derive from
    the same filtered DataFrame. The selection-on-build comes from
    State (defensive — in practice update_die_selection clears it
    first, but reading it lets a fresh page render with whatever the
    store held at the time).
    """
    lots = lots or []
    wafers = wafers or []
    params = params or []

    df = data.RAW_DF[
        data.RAW_DF["lot_id"].isin(lots)
        & data.RAW_DF["wafer_id"].isin(wafers)
        & data.RAW_DF["test_name"].isin(params)
    ]
    sel = [tuple(d) for d in (store_data or {}).get("dies", [])]

    bp_fig = make_box_plot_figure(df, params, selected_dies=sel)
    wm_fig = make_wafer_maps_figure(df, params, selected_dies=sel)
    stats_long = data.compute_stats_by_lotwafer(df, params)
    stats_table = make_boxplot_stats_table(stats_long, params)

    return bp_fig, wm_fig, stats_table


# --- Patch selection styling on both charts -------------------------
# Triggered when die-selection-store changes (user lassoed/clicked or
# dropdowns cleared). Two things happen per chart:
#
#   1. For every trace whose customdata identifies dies, recompute
#      `selectedpoints` (None = no active selection / default
#      styling; list = those indices selected, others unselected).
#   2. On the chart that did NOT originate the gesture, clear
#      `layout.selections` so the stale lasso outline disappears.
#      (Plotly uses layout.selections as the source of truth for
#      which points are "user-selected" when it's non-empty,
#      overriding the selectedpoints we set, so this clear is
#      required for cross-chart sync.)
#
# Clearing layout.selections makes Plotly fire a synthetic
# selectedData=null event back to the server. That null is
# recognized and skipped by update_die_selection's bounce-signature
# check (source mismatch + arrived within 300ms of the last
# update), so it doesn't wipe the just-set selection.

@callback(
    Output("boxplot-graph", "figure", allow_duplicate=True),
    Output("wafermaps-graph", "figure", allow_duplicate=True),
    Input("die-selection-store", "data"),
    State("boxplot-graph", "figure"),
    State("wafermaps-graph", "figure"),
    prevent_initial_call=True,
)
def patch_selection_styling(store_data, bp_fig, wm_fig):
    """
    Apply the die-selection-store to both charts via Patch.

    Per-trace selectedpoints update keeps Plotly's reconciliation
    cheap; the layout.selections clear on the non-source chart
    triggers the bounce that update_die_selection knows to skip.
    """
    store_data = store_data or {}
    selected_dies = store_data.get("dies", [])
    source = store_data.get("source")
    sel_set = set(tuple(d) for d in selected_dies)

    def _patch_for(fig, chart_id):
        patch = Patch()
        for i, trace in enumerate((fig or {}).get("data") or []):
            cd = trace.get("customdata")
            if not cd:
                continue
            sample = cd[0]
            if not isinstance(sample, (list, tuple)) or len(sample) < 4:
                continue
            if sel_set:
                sel_idx = [
                    j for j, point_cd in enumerate(cd)
                    if (point_cd[0], point_cd[1], int(point_cd[2]), int(point_cd[3])) in sel_set
                ]
            else:
                sel_idx = None
            patch["data"][i]["selectedpoints"] = sel_idx
        if source != chart_id:
            # Stale lasso outline cleanup. The bounce this fires is
            # caught by update_die_selection's signature check.
            patch["layout"]["selections"] = []
        return patch

    return (
        _patch_for(bp_fig, "boxplot-graph"),
        _patch_for(wm_fig, "wafermaps-graph"),
    )


# --- Yield selection store ------------------------------------------
# Independent of the die-selection store. Driven only by the user's
# selection on the wafer-yield chart.

@callback(
    Output("yield-selection-store", "data"),
    Input("yield-graph", "selectedData"),
    prevent_initial_call=True,
)
def update_yield_selection(sel):
    """
    Replace the yield-selection store with the lot_wafer labels of
    the wafers the user just selected on the Wafer Yield chart.

    selectedData=None (Plotly's "click outside" event) clears the
    selection so the below-yield stats table reverts to full-dataset
    stats per spec.
    """
    if sel is None:
        return []
    points = sel.get("points") or []
    lotwafers = []
    for p in points:
        cd = p.get("customdata")
        if cd is None or len(cd) < 3:
            continue
        # customdata layout in wafer_yield.py is (lot, wafer, lot_wafer).
        lotwafers.append(cd[2])
    return lotwafers


# --- Below-yield stats table ----------------------------------------

@callback(
    Output("yield-stats-container", "children"),
    Input("yield-selection-store", "data"),
)
def update_yield_stats(selected_lotwafers):
    """
    Build the below-yield stats table.

    Scope: the user's yield-chart selection narrows it to those wafers
    across ALL parameters (the table is dropdown-independent per spec).
    With nothing selected, the table shows full-dataset stats.
    """
    if selected_lotwafers:
        full_lw = (
            data.RAW_DF["lot_id"].astype(str) + "_" + data.RAW_DF["wafer_id"].astype(str)
        )
        df = data.RAW_DF[full_lw.isin(selected_lotwafers)]
    else:
        df = data.RAW_DF

    stats = data.compute_stats(df, data.PARAMETERS)
    return make_yield_stats_table(stats)
