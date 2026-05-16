"""
Component package for the Wafer Yield Dashboard.

Re-exports the figure / table factory functions from each module so
layout.py and callbacks.py can write `from components import
make_wafer_yield_figure` instead of reaching into submodules. Keeping
this list explicit (rather than star-importing) makes the public surface
of the package visible at a glance.
"""

# Each submodule exposes pure factory functions — no Dash app singleton
# is touched in this file, so importing components/ does not trigger
# layout creation or callback registration.
from components.wafer_yield import make_wafer_yield_figure
from components.stats_table import (
    make_yield_stats_table,
    make_boxplot_stats_table,
)
from components.box_plot import make_box_plot_figure
from components.wafer_maps import make_wafer_maps_figure

__all__ = [
    "make_wafer_yield_figure",
    "make_yield_stats_table",
    "make_boxplot_stats_table",
    "make_box_plot_figure",
    "make_wafer_maps_figure",
]
