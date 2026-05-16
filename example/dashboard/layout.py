"""
Page layout for the Wafer Yield Dashboard.

Defines the dbc.Container hierarchy and the two dcc.Store components
for cross-chart state (yield selection / die selection). Initial figures
and tables are built here so the page renders meaningfully on first
load — callbacks then update them as the user interacts.
"""

from dash import dcc, html
import dash_bootstrap_components as dbc

import data
from components import (
    make_wafer_yield_figure,
    make_yield_stats_table,
    make_boxplot_stats_table,
    make_box_plot_figure,
    make_wafer_maps_figure,
)


# Initial selection: matches the spec's defaults — first lot
# alphabetically, every wafer, the first parameter in CSV natural order.
DEFAULT_LOT = data.LOTS[:1]
DEFAULT_WAFER = list(data.WAFERS)
DEFAULT_PARAM = data.PARAMETERS[:1]


def _initial_filtered_df():
    """
    Slice RAW_DF by the default dropdown selection.

    Pulled into a helper so the three "initial state" builders below
    don't repeat the same filter logic and can't drift apart.
    """
    return data.RAW_DF[
        (data.RAW_DF["lot_id"].isin(DEFAULT_LOT))
        & (data.RAW_DF["wafer_id"].isin(DEFAULT_WAFER))
        & (data.RAW_DF["test_name"].isin(DEFAULT_PARAM))
    ]


def _dropdown_with_select_all(label, dropdown_id, button_id, options, value):
    """
    Build a labelled multi-select dropdown with a 'Select All' button.

    Pulled into a helper because the three dropdowns share the same
    layout — keeping them in lockstep guarantees that if we change
    spacing or the button label later, all three update together.
    """
    return dbc.Col([
        dbc.Label(label, html_for=dropdown_id, className="mb-1 fw-bold"),
        dbc.InputGroup([
            dcc.Dropdown(
                id=dropdown_id,
                options=[{"label": o, "value": o} for o in options],
                value=value,
                multi=True,
                clearable=True,
                className="flex-grow-1",
                style={"minWidth": "200px"},
            ),
            dbc.Button(
                "All",
                id=button_id,
                color="secondary",
                outline=True,
                size="sm",
            ),
        ], className="flex-nowrap"),
    ], width=4)


def serve_layout():
    """
    Build the full page layout tree.

    Wrapped in a function (rather than a module-level constant) so that
    Dash can call it on each page load — that way the initial figures
    are computed against the current RAW_DF rather than a snapshot
    captured at import time.
    """
    # Pre-compute the data the four initial figures/tables need so
    # we only filter the dataframe once per render.
    initial_df = _initial_filtered_df()
    yield_df = data.compute_yield(data.RAW_DF)
    yield_stats = data.compute_stats(data.RAW_DF, data.PARAMETERS)
    boxplot_stats_long = data.compute_stats_by_lotwafer(initial_df, DEFAULT_PARAM)

    return dbc.Container(fluid=True, children=[

        # --- heading ----------------------------------------------
        html.H1(
            "Wafer Yield Dashboard — CS MANTECH Demo",
            className="mt-3 mb-3",
        ),

        # --- cross-chart selection state --------------------------
        # Two stores so the yield-chart selection (drives only the
        # below-yield stats table) stays independent of the die
        # selection (round-trips between box plot and wafer maps).
        dcc.Store(id="yield-selection-store", data=[]),
        # die-selection-store carries the selected dies, the chart
        # that triggered the latest update, and the timestamp of that
        # update. "source" tells patch_selection_styling which chart's
        # lasso outline to leave alone; "ts" lets
        # update_die_selection identify and skip the synthetic null
        # events Plotly fires immediately after the layout.selections
        # patch — see callbacks.py for the bounce signature.
        dcc.Store(id="die-selection-store",
                  data={"dies": [], "source": None, "ts": 0}),

        # --- selection panel --------------------------------------
        # Three multi-dropdowns + Select All buttons in a single row,
        # equal-width columns so the controls line up.
        dbc.Row([
            _dropdown_with_select_all(
                "Lot ID", "lot-dropdown", "lot-select-all",
                data.LOTS, DEFAULT_LOT,
            ),
            _dropdown_with_select_all(
                "Wafer ID", "wafer-dropdown", "wafer-select-all",
                data.WAFERS, DEFAULT_WAFER,
            ),
            _dropdown_with_select_all(
                "Parameter", "param-dropdown", "param-select-all",
                data.PARAMETERS, DEFAULT_PARAM,
            ),
        ], className="mb-4 g-2"),

        # --- main content row -------------------------------------
        # Left col (4/12): wafer-yield chart + stats table. Right col
        # (8/12): trellised box plot + stats table. The 4/8 split
        # mirrors the source Spotfire layout.
        dbc.Row([
            dbc.Col([
                dcc.Graph(
                    id="yield-graph",
                    figure=make_wafer_yield_figure(yield_df),
                    config={"displaylogo": False},
                ),
                html.Div(
                    id="yield-stats-container",
                    children=make_yield_stats_table(yield_stats),
                    className="mt-3",
                ),
            ], width=4),
            dbc.Col([
                dcc.Graph(
                    id="boxplot-graph",
                    figure=make_box_plot_figure(initial_df, DEFAULT_PARAM),
                    config={"displaylogo": False},
                ),
                html.Div(
                    id="boxplot-stats-container",
                    children=make_boxplot_stats_table(boxplot_stats_long, DEFAULT_PARAM),
                    className="mt-3",
                ),
            ], width=8),
        ], className="mb-4"),

        # --- wafer maps row (full width) --------------------------
        dbc.Row([
            dbc.Col([
                dcc.Graph(
                    id="wafermaps-graph",
                    figure=make_wafer_maps_figure(initial_df, DEFAULT_PARAM),
                    config={"displaylogo": False},
                ),
            ], width=12),
        ]),

    ], className="pb-4")
