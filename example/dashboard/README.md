# Example Dashboard — Plotly Dash App

The wafer-yield web app produced by sending `../prompt.txt` to Claude.
This is the *output* of the prompt-template workflow, included so you
can see what a complete result looks like before running it yourself.

## Running it

```
pip install -r requirements.txt
python app.py
```

Then open `http://127.0.0.1:8050` in a browser.

The app reads from `data/wafer_data.csv` (a copy of the sample dataset
in `../data/`). If you regenerate the data via `../data/generator.py`,
copy the new CSV here or update the path in `data.py`.

## What is here

| Path | What it is |
|------|-----------|
| `app.py` | Entry point — wires server, layout, and callbacks |
| `server.py` | Dash singleton app instance |
| `layout.py` | Page layout (charts, filters, wafer map grid) |
| `callbacks.py` | Interactivity: cross-chart selection, filter wiring |
| `components/` | Per-chart modules (wafer_yield, box_plot, wafer_maps, stats_table) |
| `data.py` | CSV loading + Cpk and selection-key helpers |
| `data/wafer_data.csv` | Local copy of the sample dataset |
| `requirements.txt` | Pinned dependencies (dash, plotly, pandas, numpy) |
| `design.md` | Claude's design markdown (Part A of the workflow) |
| `plan.md` | Claude's implementation plan (Part B of the workflow) |
| `review.md` | Self-review notes Claude wrote during build |

## Reading the code

Every module is heavily commented — the prompt template asks for that
explicitly so the output is auditable by people who don't write Dash
every day. `design.md` and `plan.md` are part of the deliverable, not
scaffolding: they document what was decided and why before any code
was written.

If you change something and the cross-chart selection breaks, start in
`callbacks.py` — the bounce-mechanism gate (signature-based) is the
non-obvious bit.
