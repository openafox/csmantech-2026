"""
Wafer Yield Dashboard — entry point.

Wires the singleton app from server.py to the layout and callbacks,
then starts the development server. `python app.py` is the only
command needed after `pip install -r requirements.txt`.
"""

# Import order matters: server creates the app, layout defines the
# tree, callbacks register handlers. Importing each module triggers
# its side-effects (callback registration in callbacks.py).
from server import app
from layout import serve_layout
import callbacks  # noqa: F401  imported for side-effect of callback registration


# Use a callable layout so Dash rebuilds initial figures on each page
# load rather than capturing them at import time. Keeps the app's
# first render in sync with the latest RAW_DF.
app.layout = serve_layout


if __name__ == "__main__":
    # Default Dash dev server. host=127.0.0.1 keeps it local-only;
    # debug=False because the spec doesn't ask for the dev tools and
    # debug mode reloads on every file save (noisy in production demo).
    app.run(host="127.0.0.1", port=8050, debug=False)
