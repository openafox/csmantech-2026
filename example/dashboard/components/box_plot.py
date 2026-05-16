"""
Trellised box plot for the Wafer Yield Dashboard.

Per parameter (one subplot row) we render two traces per visible
lot_wafer: a `Box` trace (the orange box, no internal points) and a
jittered `Scattergl` overlay (the selection layer — its customdata is
the die identifier that round-trips with the wafer maps).
"""

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from data import LIMITS, lot_wafer as _lw


# Visual constants. Box fill is Spotfire-orange; selected scatter points
# turn blue per the spec; unselected points fade rather than recolor so
# selection direction is unambiguous.
BOX_FILL = "#f4a261"
BOX_LINE = "#264653"
POINT_COLOR = "#e76f51"
SELECTED_COLOR = "#1f77b4"

# Max horizontal half-width of the scatter overlay at the densest point
# of the distribution. Picked to roughly match the box width (0.55) so
# the violin and the box read as one visual unit.
JITTER_MAX_HALF_WIDTH = 0.27


def _density_jitter(values, rng, max_half_width=JITTER_MAX_HALF_WIDTH, n_bins=30):
    """
    Return per-point horizontal jitter whose envelope traces the
    value distribution's density (violin-plot silhouette).

    Implementation: bucket the values into a histogram, look up each
    point's bucket count, scale the jitter band at that point by
    (count / max_count). Pure numpy; no scipy dependency. The band
    is uniform within (–scale, +scale), so the cloud's *width* at
    each y matches density while the *fill* inside the band stays
    visually busy.

    Edge cases:
      - <2 values: collapse to a tiny zero-width column (no density
        to estimate).
      - All values identical: histogram has one populated bin,
        scale=1 everywhere, behaves like uniform jitter.
    """
    n = len(values)
    if n < 2:
        return rng.uniform(-max_half_width * 0.05, max_half_width * 0.05, size=n)
    counts, edges = np.histogram(values, bins=n_bins)
    bin_idx = np.clip(np.digitize(values, edges) - 1, 0, len(counts) - 1)
    density = counts[bin_idx].astype(float)
    max_d = density.max()
    if max_d == 0:
        return np.zeros(n)
    scale = (density / max_d) * max_half_width
    return rng.uniform(-1.0, 1.0, size=n) * scale


def _empty_figure(message):
    """
    Return a Figure with just a centered annotation.

    Used when the dropdown filters resolve to no rows. We render a
    sized empty figure rather than returning None so the layout slot
    keeps its proportions and the user sees the placeholder text.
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


def make_box_plot_figure(df_filtered, parameters, selected_dies=None):
    """
    Build the trellised box plot.

    Args:
        df_filtered: rows from RAW_DF restricted to the dropdowns'
            current Lot / Wafer / Parameter selection.
        parameters: ordered list of parameters to render (one subplot
            row per item).
        selected_dies: list of (lot, wafer, row, col) tuples that
            should be highlighted (parameter-agnostic per the spec)
            or None when there's no active selection.

    Returns:
        plotly.graph_objects.Figure.

    Design decisions:
    - Numeric x axis with manual tickvals/ticktext rather than a
      categorical axis, because we need fractional jitter on the
      points and Plotly doesn't jitter categorical-axis values.
    - `Scattergl` for the per-die overlay (high counts), `go.Scatter`
      via `go.Box` for the box itself (no benefit to WebGL).
    - One Box trace per (param, lot_wafer) so we can attach a custom
      hovertemplate showing the box's specific stats. Plotly's
      built-in box hover shows different fields and can't be tuned
      per-box from a single multi-x trace.
    """
    # Bail out early so callers can rely on a non-empty figure being
    # meaningful. Empty parameters or empty filter both land here.
    if df_filtered.empty or not parameters:
        return _empty_figure("Box Plot — make a selection above")

    selected_set = set(tuple(d) for d in (selected_dies or []))

    # Stable alphabetical ordering of visible lot_wafer pairs. sorted()
    # over a set of (lot, wafer) tuples gives lot-then-wafer ordering,
    # which matches simple alphabetical sort of the joined label.
    unique_lw = sorted(set(zip(df_filtered["lot_id"], df_filtered["wafer_id"])))
    if not unique_lw:
        return _empty_figure("Box Plot — make a selection above")
    lotwafer_labels = [_lw(l, w) for l, w in unique_lw]
    # Two-line display labels so all ten lot_wafer columns fit
    # horizontally when both lots × five wafers are visible.
    lotwafer_display = [f"{l}<br>{w}" for l, w in unique_lw]
    lw_to_x = {label: i for i, label in enumerate(lotwafer_labels)}

    # One subplot row per parameter, single column. vertical_spacing
    # 0.05 keeps panels close together while leaving just enough room
    # for the two-line lot/wafer tick labels at the bottom of each
    # panel and the parameter title at the top of the next.
    fig = make_subplots(
        rows=len(parameters),
        cols=1,
        shared_xaxes=False,
        vertical_spacing=0.05,
        subplot_titles=parameters,
    )

    for row_idx, param in enumerate(parameters, start=1):
        param_df = df_filtered[df_filtered["test_name"] == param]

        # --- box traces (one per visible lot_wafer) ------------------
        # Each trace has a fixed x position so its hovertemplate can
        # reference that lot/wafer's stats by interpolating Python
        # values into the format string at build time.
        for (lot, wafer), label in zip(unique_lw, lotwafer_labels):
            sub = param_df[
                (param_df["lot_id"] == lot) & (param_df["wafer_id"] == wafer)
            ]["value"].dropna()
            if sub.empty:
                continue
            xpos = lw_to_x[label]
            median = sub.median()
            q1 = sub.quantile(0.25)
            q3 = sub.quantile(0.75)
            mn = sub.min()
            mx = sub.max()
            fig.add_trace(
                go.Box(
                    y=sub,
                    x=[xpos] * sub.size,
                    width=0.55,
                    fillcolor=BOX_FILL,
                    line=dict(color=BOX_LINE, width=1),
                    boxpoints=False,
                    showlegend=False,
                    hovertemplate=(
                        f"Lot: {lot}<br>Wafer: {wafer}<br>"
                        f"Median: {median:.3f}<br>"
                        f"Q1: {q1:.3f}<br>Q3: {q3:.3f}<br>"
                        f"Min: {mn:.3f}<br>Max: {mx:.3f}<extra></extra>"
                    ),
                ),
                row=row_idx, col=1,
            )

        # --- scatter overlay (the selection layer) ------------------
        # Built once per panel as a single Scattergl trace covering all
        # die for that parameter. customdata carries (lot, wafer, row,
        # col) so the click/select callback can map back to die IDs.
        # Jitter uses a deterministic per-parameter seed so the visual
        # layout is stable across re-renders.
        #
        # Jitter is density-aware: each lot_wafer's points get
        # horizontal spread proportional to that lot_wafer's value
        # distribution at each y (violin-plot silhouette). Computed
        # per-lot_wafer because each wafer has its own distribution.
        die_df = param_df[["lot_id", "wafer_id", "die_row", "die_col", "value"]].dropna()
        if die_df.empty:
            # No points means no selection layer for this row, but the
            # box traces (if any) still render fine.
            continue
        labels = die_df["lot_id"].astype(str) + "_" + die_df["wafer_id"].astype(str)
        x_base = labels.map(lw_to_x).to_numpy()
        rng = np.random.default_rng(seed=abs(hash(param)) & 0xFFFFFFFF)
        jitter = np.zeros(len(die_df))
        for label in labels.unique():
            mask = (labels == label).to_numpy()
            sub_values = die_df.loc[mask, "value"].to_numpy()
            jitter[mask] = _density_jitter(sub_values, rng)
        x_jittered = x_base + jitter

        customdata = [
            [lot, wafer, int(r), int(c)]
            for lot, wafer, r, c in zip(
                die_df["lot_id"].astype(str),
                die_df["wafer_id"].astype(str),
                die_df["die_row"],
                die_df["die_col"],
            )
        ]

        # selectedpoints semantics: None means "no active selection"
        # (Plotly uses base style for every point); a list (possibly
        # empty) means "selection active" (selected/unselected style
        # applies, with empty list dimming everything).
        if selected_set:
            sel_idx = [
                i for i, cd in enumerate(customdata)
                if (cd[0], cd[1], cd[2], cd[3]) in selected_set
            ]
        else:
            sel_idx = None

        fig.add_trace(
            go.Scattergl(
                x=x_jittered,
                y=die_df["value"],
                mode="markers",
                marker=dict(size=3, color=POINT_COLOR, opacity=0.12),
                customdata=customdata,
                # hoverinfo='skip' makes the scatter overlay transparent
                # to the hover pipeline so the box trace's per-box stats
                # tooltip wins, even when the cursor is over a scatter
                # point. Lasso/click selection still works — those use
                # a separate (drag/click) event path.
                hoverinfo="skip",
                showlegend=False,
                selectedpoints=sel_idx,
                selected=dict(marker=dict(color=SELECTED_COLOR, opacity=1.0, size=6)),
                unselected=dict(marker=dict(opacity=0.06)),
            ),
            row=row_idx, col=1,
        )

        # --- LSL / USL reference lines ------------------------------
        # add_hline targets a specific subplot via row/col. Skipped
        # for pass_fail because that parameter has no spec limits.
        lsl, usl = LIMITS.get(param, (None, None))
        if lsl is not None and usl is not None:
            fig.add_hline(
                y=usl, line=dict(color="#c0392b", width=1, dash="dash"),
                row=row_idx, col=1,
                annotation_text=f"USL={usl:g}", annotation_position="top right",
            )
            fig.add_hline(
                y=lsl, line=dict(color="#c0392b", width=1, dash="dash"),
                row=row_idx, col=1,
                annotation_text=f"LSL={lsl:g}", annotation_position="bottom right",
            )

        # Tick labels for this subplot: map numeric positions back to
        # the two-line lot/wafer display labels (lot on top, wafer
        # below). Horizontal + slightly smaller font so they don't
        # eat as much vertical space between stacked panels.
        fig.update_xaxes(
            tickmode="array",
            tickvals=list(range(len(lotwafer_labels))),
            ticktext=lotwafer_display,
            tickangle=0,
            tickfont=dict(size=10),
            row=row_idx, col=1,
        )
        fig.update_yaxes(title_text="value", row=row_idx, col=1)

    # Whole-figure layout: dragmode='select' enables box-select by
    # default; clickmode='event+select' makes single clicks register
    # as selection events (not just hover events).
    fig.update_layout(
        title=dict(text="Box Plot", x=0, xanchor="left", font=dict(size=14)),
        margin=dict(l=50, r=20, t=40, b=40),
        height=max(280, 260 * len(parameters) + 40),
        dragmode="select",
        clickmode="event+select",
        hovermode="closest",
        showlegend=False,
    )
    return fig
