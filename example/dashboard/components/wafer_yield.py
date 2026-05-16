"""
Wafer Yield line chart.

Renders one marker per (lot_id, wafer_id) so individual points can be
clicked or lasso/box-selected. The chart is independent of the three
filtering dropdowns — it always shows the entire dataset — and is the
only chart that drives the below-yield stats table.
"""

import plotly.graph_objects as go


def make_wafer_yield_figure(yield_df, selected_lotwafers=None):
    """
    Build the wafer yield Figure.

    Args:
        yield_df: DataFrame from data.compute_yield (lot_id, wafer_id,
            lot_wafer, yield_pct). Already sorted by lot_wafer.
        selected_lotwafers: list of selected lot_wafer strings (drives
            point-style selection state) or None.

    Returns:
        plotly.graph_objects.Figure with one Scatter trace (lines+markers).

    Design decision: render with go.Scatter rather than Scattergl. The
    yield trace has at most ~50 points (lots × wafers) so the WebGL
    path adds no value and gives slightly worse selection behavior on
    small traces.
    """
    selected_set = set(selected_lotwafers or [])

    # Indices into yield_df of currently-selected points. Plotly uses
    # `selectedpoints` to drive the selected/unselected marker style;
    # passing None when nothing is selected restores the default look.
    if selected_set:
        selected_idx = [
            i for i, lw in enumerate(yield_df["lot_wafer"]) if lw in selected_set
        ]
    else:
        selected_idx = None

    # customdata carries (lot_id, wafer_id, lot_wafer) per point so the
    # hovertemplate and the click/select callback both have a stable
    # identifier without parsing the categorical axis label.
    customdata = list(
        zip(yield_df["lot_id"], yield_df["wafer_id"], yield_df["lot_wafer"])
    )

    # Single trace renders both the connecting line and the markers.
    # Marker styling drives both default and selected/unselected states
    # so the user sees a clear visual cue when wafers are picked.
    trace = go.Scatter(
        x=yield_df["lot_wafer"],
        y=yield_df["yield_pct"],
        mode="lines+markers",
        marker=dict(size=10, color="#2a9d8f"),
        line=dict(color="#2a9d8f", width=1.5),
        customdata=customdata,
        hovertemplate=(
            "Lot: %{customdata[0]}<br>"
            "Wafer: %{customdata[1]}<br>"
            "Yield: %{y:.2f}%<extra></extra>"
        ),
        selectedpoints=selected_idx,
        unselected=dict(marker=dict(opacity=0.25)),
        selected=dict(marker=dict(color="#1f77b4", size=12)),
    )

    # dragmode='select' so a click-and-drag draws a selection box by
    # default; users can toggle to lasso via the modebar. clickmode
    # 'event+select' lets single clicks fire selectedData updates
    # (without it, only drag gestures do).
    layout = go.Layout(
        title=dict(text="Wafer Yield", x=0, xanchor="left", font=dict(size=14)),
        margin=dict(l=50, r=20, t=40, b=40),
        height=240,
        dragmode="select",
        xaxis=dict(
            type="category",
            title=dict(text="lot_wafer"),
            tickangle=-45,
        ),
        yaxis=dict(
            title=dict(text="Yield (%)"),
            ticksuffix="%",
            range=[0, 100],
        ),
        clickmode="event+select",
        hovermode="closest",
        showlegend=False,
    )
    return go.Figure(data=[trace], layout=layout)
