"""
Trellised wafer maps for the Wafer Yield Dashboard.

One panel per (parameter × lot_wafer) combination. Each panel is built
from up to two `Scattergl` traces:

  - an "absent" trace (gray #cccccc) for cells that exist on the wafer
    in the full dataset but are absent from the current filter,
  - a "colored" trace for the die present in the filter, color-coded
    by value on the parameter's full-dataset range. The colored trace
    is also the selection layer.

Off-wafer positions (cells with no die anywhere in the dataset for that
lot/wafer) are simply omitted, so the page background shows through —
giving each wafer its characteristic round outline.
"""

import plotly.graph_objects as go
from plotly.subplots import make_subplots

from data import WAFER_CELLS, PARAM_RANGE, MAX_ROW, MAX_COL, lot_wafer as _lw


# Visual constants. Viridis is colorblind-safe and the Plotly default
# sequential gradient. ABSENT_COLOR matches the spec exactly.
ABSENT_COLOR = "#cccccc"
COLORSCALE = "Viridis"


def _empty_figure(message):
    """
    Return a Figure with just a centered annotation.

    Same shape as the box-plot helper so the layout slot keeps its
    visual proportions when there's nothing to render.
    """
    fig = go.Figure()
    fig.update_layout(
        annotations=[dict(text=message, x=0.5, y=0.5, xref="paper",
                          yref="paper", showarrow=False, font=dict(size=14))],
        margin=dict(l=20, r=20, t=20, b=20),
        height=300,
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
    )
    return fig


def _xaxis_name(subplot_idx):
    """
    Return Plotly's xaxis name for a 1-based subplot index.

    Plotly names the first subplot's axes 'x'/'y' and subsequent ones
    'x2'/'y2', 'x3'/'y3', etc. We use this name when anchoring a y
    axis to its own subplot's x axis for a square (1:1) aspect ratio.
    """
    return "x" if subplot_idx == 1 else f"x{subplot_idx}"


def make_wafer_maps_figure(df_filtered, parameters, lotwafers=None, selected_dies=None):
    """
    Build the trellised wafer-map grid.

    Args:
        df_filtered: rows from RAW_DF restricted by the dropdowns.
        parameters: ordered list of parameters → one subplot row each.
        lotwafers: iterable of (lot, wafer) pairs in column order. When
            None we derive them from df_filtered (alphabetical sort).
        selected_dies: list of (lot, wafer, row, col) tuples to
            highlight, or None for "no active selection". Selection is
            parameter-agnostic per the spec — the same die identifier
            highlights across every parameter row.

    Returns:
        plotly.graph_objects.Figure.

    Design decisions:
    - Two traces per panel rather than one with mixed color, because
      the gray absent-from-filter cells must not respond to selection
      and must not show a hover tooltip.
    - Square aspect via scaleanchor on each subplot's y to its own x.
      Without this, panels stretch with the layout and wafers look
      elliptical.
    - Yaxis range is reversed so die_row=1 sits at the top, matching
      the physical wafer orientation called out in the spec.
    """
    if df_filtered.empty or not parameters:
        return _empty_figure("Wafer Maps — make a selection above")

    selected_set = set(tuple(d) for d in (selected_dies or []))

    # Derive lotwafer order from the filter when the caller doesn't
    # pin it explicitly. Sorted tuples give simple alphabetical order
    # of the joined "LOT_W" string.
    if lotwafers is None:
        unique_lw = sorted(set(zip(df_filtered["lot_id"], df_filtered["wafer_id"])))
    else:
        unique_lw = list(lotwafers)
    if not unique_lw:
        return _empty_figure("Wafer Maps — make a selection above")

    lotwafer_labels = [_lw(l, w) for l, w in unique_lw]
    n_rows = len(parameters)
    n_cols = len(unique_lw)

    # subplot_titles is a flat list in row-major order. We label only
    # the top row with lot_wafer headers; left-side parameter labels
    # come from yaxis titles on the first column. Using None (rather
    # than "") on non-top rows tells Plotly to skip the annotation
    # entirely, which means no annotation space is reserved between
    # rows — eliminating the otherwise-large vertical gap.
    subplot_titles = []
    for r in range(n_rows):
        for c in range(n_cols):
            subplot_titles.append(lotwafer_labels[c] if r == 0 else None)

    fig = make_subplots(
        rows=n_rows,
        cols=n_cols,
        shared_xaxes=False,
        shared_yaxes=False,
        horizontal_spacing=0.005,
        vertical_spacing=0.015,
        subplot_titles=subplot_titles,
    )

    # Top-row column headers: drop to 10pt so all 10 lot_wafer labels
    # fit when both lots × five wafers are visible.
    fig.update_annotations(font=dict(size=10))

    for p_idx, param in enumerate(parameters, start=1):
        vmin, vmax = PARAM_RANGE.get(param, (0.0, 1.0))
        param_df = df_filtered[df_filtered["test_name"] == param]

        for lw_idx, ((lot, wafer), label) in enumerate(
            zip(unique_lw, lotwafer_labels), start=1
        ):
            panel_df = param_df[
                (param_df["lot_id"] == lot) & (param_df["wafer_id"] == wafer)
            ][["die_row", "die_col", "value"]].dropna()

            panel_cells = WAFER_CELLS.get((lot, wafer), set())
            present_cells = set(
                (int(r), int(c))
                for r, c in zip(panel_df["die_row"], panel_df["die_col"])
            )
            absent_cells = panel_cells - present_cells

            # --- absent (gray) trace ----------------------------------
            # Drawn first so colored die layer on top. hoverinfo='skip'
            # prevents tooltips on these cells per the spec.
            if absent_cells:
                abs_rows = [r for r, c in absent_cells]
                abs_cols = [c for r, c in absent_cells]
                fig.add_trace(
                    go.Scattergl(
                        x=abs_cols,
                        y=abs_rows,
                        mode="markers",
                        marker=dict(size=4, color=ABSENT_COLOR),
                        hoverinfo="skip",
                        showlegend=False,
                    ),
                    row=p_idx, col=lw_idx,
                )

            # --- colored die trace (selection layer) ------------------
            # customdata holds the die identifier and the raw value so
            # the hovertemplate and the selection callback share one
            # source of truth per point.
            if not panel_df.empty:
                customdata = [
                    [lot, wafer, int(r), int(c), float(v)]
                    for r, c, v in zip(
                        panel_df["die_row"], panel_df["die_col"], panel_df["value"]
                    )
                ]
                if selected_set:
                    sel_idx = [
                        i for i, cd in enumerate(customdata)
                        if (cd[0], cd[1], cd[2], cd[3]) in selected_set
                    ]
                else:
                    sel_idx = None

                # The right-most colored trace in each row carries the
                # row's colorbar. Positioned vertically over its row's
                # band; size scales with row count so multi-parameter
                # views still leave readable bars.
                is_last_col = (lw_idx == n_cols)
                marker_kwargs = dict(
                    size=4,
                    color=panel_df["value"],
                    colorscale=COLORSCALE,
                    cmin=vmin,
                    cmax=vmax,
                    showscale=is_last_col,
                )
                if is_last_col:
                    marker_kwargs["colorbar"] = dict(
                        x=1.01,
                        xanchor="left",
                        y=1.0 - (p_idx - 0.5) / n_rows,
                        yanchor="middle",
                        len=0.88 / n_rows,
                        thickness=10,
                        title=dict(text=param, side="right", font=dict(size=10)),
                        tickfont=dict(size=9),
                    )
                fig.add_trace(
                    go.Scattergl(
                        x=panel_df["die_col"],
                        y=panel_df["die_row"],
                        mode="markers",
                        marker=marker_kwargs,
                        customdata=customdata,
                        hovertemplate=(
                            "Lot: %{customdata[0]}<br>"
                            "Wafer: %{customdata[1]}<br>"
                            "Row %{customdata[2]}, Col %{customdata[3]}<br>"
                            "Value: %{customdata[4]:.3f}<extra></extra>"
                        ),
                        showlegend=False,
                        selectedpoints=sel_idx,
                        selected=dict(marker=dict(opacity=1.0)),
                        unselected=dict(marker=dict(opacity=0.15)),
                    ),
                    row=p_idx, col=lw_idx,
                )

            # --- axes ------------------------------------------------
            # Both axes are locked to the global grid range so every
            # wafer outline lines up across panels. Y is reversed so
            # row 1 sits at the top.
            subplot_idx = (p_idx - 1) * n_cols + lw_idx
            fig.update_xaxes(
                range=[0.5, MAX_COL + 0.5],
                showticklabels=False,
                showgrid=False,
                zeroline=False,
                row=p_idx, col=lw_idx,
            )
            fig.update_yaxes(
                range=[MAX_ROW + 0.5, 0.5],
                showticklabels=False,
                showgrid=False,
                zeroline=False,
                scaleanchor=_xaxis_name(subplot_idx),
                scaleratio=1,
                row=p_idx, col=lw_idx,
            )
            if lw_idx == 1:
                # Parameter label sits as the y-axis title of the first
                # column only — a poor man's row label without using
                # absolute-positioned annotations.
                fig.update_yaxes(title_text=param, row=p_idx, col=lw_idx)

    # Whole-figure layout. Height is computed from the column count so
    # the figure exactly fills its panels — without this, Plotly's
    # scaleanchor (square aspect) leaves big "padding" gaps inside each
    # subplot to honour the aspect ratio, and the gaps register as
    # selectable plotting area. We assume the full-width Bootstrap
    # container is ~1100px wide and clamp panel size so few-column
    # views don't blow up vertically.
    approx_panel_size = min(1100 / max(n_cols, 1), 250)
    height = int(approx_panel_size * n_rows + 80)
    fig.update_layout(
        title=dict(text="Wafer Maps", x=0, xanchor="left", font=dict(size=14)),
        margin=dict(l=80, r=80, t=40, b=20),
        height=height,
        dragmode="select",
        clickmode="event+select",
        hovermode="closest",
        showlegend=False,
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig
