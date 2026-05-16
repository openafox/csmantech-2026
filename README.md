# AI: Slop or Taking Our Jobs?
### CS MANTECH 2026 Workshop — Austin Fox, Qorvo

Companion repo for the talk. Contains the reusable prompt template, a complete
worked example, and the full presentation source (slides, build scripts, talk
script, generated charts, demo videos).

Dual-licensed — Copyright © 2026 Qorvo, Inc. See [Licensing](#licensing).

---

## For Attendees: Start Here

### `prompt_template.md` — the main takeaway

A structured prompt template for porting any BI dashboard to a Plotly Dash web
application using Claude. Fill in the sections for your own dashboard, attach
screenshots, and send.

Each section includes annotated guidance explaining what to include and why.
The template covers:
- A review-before-build step that surfaces gaps before any code is written
- Standing code quality instructions (commenting, structure, dependency handling)
- Dashboard overview with screenshot guidance
- Data source description (CSV or database)
- Chart inventory and interactivity inventory
- Business logic (calculations, thresholds, edge cases)
- Output requirements

### `example/` — the worked example

The wafer yield dashboard from the demo, end to end:

| Path | What it is |
|------|-----------|
| `example/prompt.txt` | The prompt template filled in for the wafer dashboard — read this to see what a complete, well-specified prompt looks like |
| `example/data/wafer_data.csv` | Synthetic GaAs HEMT wafer data used in the demo |
| `example/wafer_data.dxp` | Source Spotfire dashboard (requires Spotfire license to open) |
| `example/screenshots/` | Dashboard screenshots used by the prompt |
| `example/dashboard/` | The Plotly Dash app produced by the workflow |

---

## Running the Example Dashboard

```
cd example/dashboard
pip install -r requirements.txt
python app.py
```

Open `http://localhost:8050` in a browser.

---

## Presentation Source

See [`presentation/README.md`](presentation/README.md). The talk script, chart
generators, demo videos, and slide-build script are all here so you can
reconstruct the talk.

**The built `.pptx` is intentionally not shipped.** The original deck was
built against an internal Qorvo PowerPoint template that isn't
redistributed, and the resulting file embeds the corporate template's
master, layouts, and classification metadata. Rather than scrub them
piecemeal, the deck is rebuilt from source. To produce a deck:

```
cd presentation/slides
pip install -r ../requirements.txt
python build_slides.py
```

This generates `cs-mantech-2026.pptx` (and a flat-image fallback) using
the neutral styled stub at `presentation/assets/pptx_template.pptx`.

**Heads up: the rebuilt deck will not look like the one delivered at CS MANTECH.**
Slide layouts, fonts, brand colors, and master elements (title bars,
footers, logos) live in the original corporate template and don't
transfer to the stub. Slide *content* and *positioning* are correct;
*visual styling* will look generic, and a few title placeholders may
render in default fonts. The build is meant to be a working starting
point — bring your own styling on top.

---

## Note on the Spotfire File

`example/wafer_data.dxp` requires a Spotfire license to open. The CSV at
`example/data/wafer_data.csv` contains the same data and works without any
special software. The Dash app reads from the CSV.

---

## Licensing

This repo is dual-licensed:

**Apache 2.0** ([`LICENSE`](LICENSE)) — applies to the *tools*, intended for
commercial and personal use:
- `prompt_template.md` (the prompt template itself)
- `example/` (the worked example, dashboard code, sample data)
- `presentation/slides/build_slides.py` and `presentation/assets/generated/*.py`
  (build scripts and chart generators)
- `presentation/assets/pptx_template.pptx` (the neutral template stub)

Use these at work, modify them, ship them. Attribution required per Apache 2.0.

**CC BY-NC-SA-4.0** ([`LICENSE-CC-BY-NC-SA-4.0.txt`](LICENSE-CC-BY-NC-SA-4.0.txt))
— applies to the *talk performance*:
- `presentation/slides/talk_script.md`
- `presentation/docs/talk_design.md` and `presentation/docs/build_plan.md`
- `presentation/assets/generated/gen_*.png` (talk-specific charts)
- `presentation/assets/videos/*.mp4` (demo recordings)
- `presentation/assets/images/demo/*.png` (demo screenshots)
- The deck (`cs-mantech-2026.pptx`) you produce by running `build_slides.py`

These can be shared and adapted with attribution, but not used commercially,
and any derivatives must carry the same license.

## Attribution

- xkcd comics (`presentation/assets/images/memes/`) by Randall Munroe, licensed
  CC BY-NC 2.5. See `presentation/assets/images/memes/xkcd_reference.md`.
- News-headline screenshots are reproduced for educational commentary; sources
  and dates are listed in `presentation/assets/images/news/README.txt`.
