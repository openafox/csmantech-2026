# Example — Wafer Yield Dashboard

This directory contains a complete, filled-in example of the prompt template
from `prompt_template.md` in the repo root. It uses the wafer yield dashboard
from the CS MANTECH 2026 talk.

## What this looks like

![Wafer yield dashboard built from this prompt](screenshots/full.png)

## What is here

| Path | What it is |
|------|-----------|
| `prompt.txt` | The prompt to send to Claude — copy the entire file |
| `screenshots/` | Dashboard screenshots referenced by the prompt |
| `wafer_data.dxp` | Original Spotfire file the prompt was written against (requires Spotfire to open) |
| `data/` | Sample dataset, generator, tests — see `data/README.md` |
| `dashboard/` | The Plotly Dash app Claude produced from the prompt — see `dashboard/README.md` |

## How to use the prompt

1. Open `prompt.txt` and select all — the entire file is the prompt.
2. Attach the screenshots from `screenshots/` using one of these methods:
   - **claude.ai:** click the paperclip icon before sending
   - **Claude Code CLI:** use `@path/to/screenshot.png` syntax in your message
   - **API:** include as `image` content blocks in the user message
3. Paste the prompt into Claude and send.
4. Claude will confirm its understanding and produce a validation checklist
   before writing any code. Review the checklist, then confirm to proceed.

The `[Attach screenshot: ...]` lines in `prompt.txt` are placeholders — replace
them with the images you attach when sending the message.

## Running the example dashboard

The completed dashboard from the talk is in `dashboard/`. To run it:

```
cd dashboard
pip install -r requirements.txt
python app.py
```

Then open `http://127.0.0.1:8050`. See `dashboard/README.md` for what's
inside and `data/README.md` for how to regenerate the sample dataset.
