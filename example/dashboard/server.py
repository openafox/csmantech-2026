"""
Singleton Dash app instance for the Wafer Yield Dashboard.

This module exists ONLY to create the `app` object so every other module
(layout.py, callbacks.py, components/*) can import the same instance
without creating a circular import. server.py imports nothing from the
project — that asymmetry is what keeps the dependency graph acyclic.
"""

# Design decision: import dash_bootstrap_components only for the BOOTSTRAP
# stylesheet URL. Keeping component-class imports out of this file means
# server.py never depends on anything that may itself want to import `app`.
from dash import Dash
import dash_bootstrap_components as dbc

# Design decision: suppress_callback_exceptions=True is required because
# layout.py instantiates dropdowns/graphs while callbacks.py registers
# callbacks that target the same IDs. Dash validates that every callback
# Input/Output id exists in the layout at startup; with multi-module
# wiring, the validation runs before all imports are complete and would
# otherwise raise. Suppressing the check is the standard Dash pattern
# for this app structure.
app = Dash(
    __name__,
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    suppress_callback_exceptions=True,
    title="Wafer Yield Dashboard",
)

# Expose the underlying Flask server for WSGI deployment (gunicorn etc.).
# Not used in development, but free to include and idiomatic for Dash apps.
server = app.server
