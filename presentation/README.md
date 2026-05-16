# Presentation Source — CS MANTECH 2026

Everything used to build the talk, included to show the process.

## What is here

| Path | What it is |
|------|-----------|
| `slides/talk_script.md` | Full speaker notes |
| `slides/build_slides.py` | Script that generates the PPTX from scratch |
| `slides/cs-mantech-2026.pptx` | The built deck |
| `assets/generated/generate_charts.py` | Generates the chart PNGs used in the deck |
| `assets/screenshots/` | Headline screenshot images for slides 2 & 3 |
| `docs/` | Talk design notes, build plan, workshop context |
| `refrences/` | Source PDFs cited in the talk |

## Rebuilding the deck

```
cd slides
pip install -r ../requirements.txt
python build_slides.py
```

**Note on styling:** the build falls back to the neutral stub at
`assets/pptx_template.pptx` when the original corporate template isn't
present, which is the case in this public copy. The fallback build runs
cleanly, but the resulting deck won't look like the delivered version —
slide layouts, fonts, brand colors, and master elements (title bars,
footers, logos) live in the corporate template and don't transfer to
the stub. Content and positioning are correct; visual styling will be
generic. The build is intended as a working starting point — bring your
own styling on top.

## Regenerating chart images

```
cd assets/generated
python generate_charts.py
```

## Recording demo videos

Every clip in `assets/videos/*.mp4` was recorded with
[ScreenToGif](https://www.screentogif.com/) — a free, open-source Windows
screen recorder by Nicke Manarin. It exports MP4, GIF, and AVI, and ships
with a frame-by-frame editor that lets you trim, crop, and insert pauses
(useful for slowing fast actions like menu clicks) without re-recording.
Save as MP4 for embedding in PowerPoint. Project files are saved as `.stg`.

The built-in Windows Snipping Tool (`Win+Shift+S` → record button) works
too if you'd rather not install anything — but it has no editor, so any
post-edits need a separate tool.

To convert MP4 → GIF (e.g. for an inline README image):

```python
from moviepy import VideoFileClip

clip = VideoFileClip("recording.mp4").subclipped(0, 10).resized(0.5)
clip.write_gif("demo.gif")
```

`subclipped(0, 10)` trims to 10 seconds; `resized(0.5)` halves the
dimensions to keep file size reasonable. Adjust both to taste.
