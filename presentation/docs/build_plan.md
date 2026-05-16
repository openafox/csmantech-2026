# CS MANTECH Talk — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the real demo workflow end-to-end: generate fun/memorable wafer data, build presentation slides, draft the Claude instruction set, validate it against a real Spotfire dashboard, iterate until it works in one shot, then record the demo.

**Philosophy:** Build the real thing and test it, rather than simulate the workflow. The instruction set is only useful if it actually produces good output — this plan proves that before the talk.

**Tech Stack:** Python 3.11+, Pillow (image loading), pandas, numpy, matplotlib, python-pptx, pytest. Dash/Plotly used only in the validation phase (step 5+).

---

## Wafer Generator Spec

**Grid:** 53×53 dies, CENTER=26, WAFER_RADIUS=25.5 → ~2040 active dies, ~47×47 effective image canvas

**Two render modes:**
- `binary`: pixel brightness thresholded to True/False → pass/fail wafermap (red/green)
- `heatmap`: pixel brightness mapped linearly from parameter LSL→USL → continuous heatmap. All dies technically pass (100% yield). The image appears as a colored parameter gradient.

**10 patterns (2 lots × 5 wafers):**

| Wafer | Pattern | Mode | Source |
|-------|---------|------|--------|
| LOT001/W01 | smiley | binary | programmatic |
| LOT001/W02 | heart | binary | programmatic |
| LOT001/W03 | question_mark | binary | programmatic |
| LOT001/W04 | pi | binary | programmatic |
| LOT001/W05 | csmantech | heatmap | `docs/cs-mantech-logo.png` |
| LOT002/W01 | spotfire_logo | heatmap | `docs/spotfire_logo.png` |
| LOT002/W02 | python_logo | heatmap | programmatic bitmap |
| LOT002/W03 | claude_logo | heatmap | programmatic bitmap |
| LOT002/W04 | qorvo_logo | heatmap | `docs/qorvo-logo.png` |
| LOT002/W05 | databricks_logo | heatmap | programmatic bitmap |

**Heatmap yield:** Pixel brightness is mapped to a range slightly wider than LSL→USL using a tunable `fail_fraction` (default 0.08). The darkest and brightest ~8% of pixel values map outside spec, creating natural fail clusters at high-contrast edges. Resulting yield: ~85–95% depending on image contrast. No wafer is 100% pass.

---

## Phases Overview

| Phase | Who | Deliverable |
|-------|-----|-------------|
| 1 — Wafer Data + Images | We build | `generator.py`, `data/` CSVs, wafermap preview images |
| 2 — Slides Foundation | We build | `slides/talk_draft.pptx` from Qorvo template |
| 3 — Instruction Set Draft | We build | `instruction_set/prompt_template.md` v1 |
| 4 — Spotfire Dashboard | **User builds manually** | Spotfire dashboard file + screenshots |
| 5–6 — Validation Loop | We iterate together | Refined `prompt_template.md`, working Dash app |
| 7 — Demo Recording | User records | `demo/` screen recording + narration script |
| 8 — Finalize | We build | Final slides with screenshots + QR code, GitHub release |

---

## Domain Glossary

- **Wafer:** Circular GaAs semiconductor substrate, divided into a rectangular grid of dies.
- **Die:** One chip on the wafer, identified by `(die_row, die_col)`. Tested and assigned pass/fail.
- **Lot:** A batch of wafers processed together.
- **Vp (pinch-off voltage):** Spec: −1.5 ± 0.3 V (LSL = −1.80, USL = −1.20 V)
- **Idss (drain saturation current):** Spec: 100 ± 30 mA (LSL = 70, USL = 130 mA)
- **Gm (transconductance):** Spec: 200 ± 40 mS/mm (LSL = 160, USL = 240 mS/mm)
- **Pass/fail:** True if ALL three parameters within spec. One out-of-spec parameter = fail.
- **Cpk:** Process capability index — `min((USL−mean)/(3σ), (mean−LSL)/(3σ))`. ≥1.33 = capable.
- **SPC / I-MR chart:** Statistical Process Control — tracks per-wafer means with UCL/LCL = mean ± 3σ.

---

## File Structure

```
CSManTech/
├── generator.py               # Wafer data generator (image-pattern pass/fail)
├── requirements.txt           # Python dependencies
├── data/
│   ├── wafer_data.csv         # Full synthetic dataset (all lots/wafers)
│   └── previews/              # PNG previews of each wafermap pattern
│       ├── smiley.png
│       ├── python_logo.png
│       ├── claude_logo.png
│       └── csmantech_logo.png
├── slides/
│   └── talk_draft.pptx        # Presentation deck (from Qorvo template)
├── instruction_set/
│   ├── prompt_template.md     # Claude prompt for attendees (iterated)
│   └── CHANGELOG.md           # Notes on what changed between versions
├── tests/
│   ├── __init__.py
│   └── test_generator.py
└── docs/
    ├── cs-mantech-logo.png    # Source logo
    ├── pptx_template.pptx
    └── superpowers/
        ├── specs/
        │   └── 2026-04-10-cs-mantech-talk-design.md
        └── plans/
            └── (this file)
```

---

## Phase 1 — Wafer Map Generator

### Why a larger grid?

The CSManTech logo (globe with grid lines), Claude logo, and Python logo all need
enough die resolution to be recognizable. A 15×15 grid gives ~13×13 active pixels
inside the circular wafer — too coarse for logos. A **21×21 grid** (~340 active dies,
~19×19 effective canvas) gives recognizable results for all planned patterns.

### Task 1: Project Setup

**Files:**
- Create: `requirements.txt`
- Create: `tests/__init__.py`
- Create: `data/` and `data/previews/` directories

- [ ] **Step 1: Create requirements.txt**

```
pandas>=2.0.0
numpy>=1.24.0
matplotlib>=3.7.0
Pillow>=10.0.0
python-pptx>=0.6.21
pytest>=7.4.0
```

- [ ] **Step 2: Create directory structure**

```bash
mkdir -p data/previews tests
touch tests/__init__.py
```

- [ ] **Step 3: Install dependencies**

```bash
pip install -r requirements.txt
```

Verify: `python -c "import pandas, numpy, matplotlib, PIL, pptx; print('OK')"`

Expected: `OK`

- [ ] **Step 4: Commit**

```bash
git init
git add requirements.txt tests/__init__.py
git commit -m "chore: project setup and dependencies"
```

---

### Task 2: Wafer Data Generator with Image Patterns

**Files:**
- Create: `generator.py`
- Create: `tests/test_generator.py`

The generator produces a multi-lot, multi-wafer dataset where each wafer's pass/fail
pattern matches a target image. Parameters (Vp, Idss, Gm) are generated consistently:
fail dies have at least one parameter forced outside spec; pass dies have all parameters
inside spec. This preserves physical realism while embedding the image.

- [ ] **Step 1: Write failing tests**

Create `tests/test_generator.py`:

```python
"""Tests for generator.py."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import pytest
import pandas as pd
import numpy as np


def test_generate_wafer_returns_dataframe():
    from generator import generate_wafer
    df = generate_wafer('LOT001', 'W01', pattern='smiley', seed=0)
    assert isinstance(df, pd.DataFrame)


def test_generate_wafer_required_columns():
    from generator import generate_wafer
    df = generate_wafer('LOT001', 'W01', pattern='smiley', seed=0)
    required = {'lot_id', 'wafer_id', 'die_row', 'die_col',
                'Vp', 'Idss', 'Gm', 'pass_fail'}
    assert required.issubset(df.columns)


def test_generate_wafer_active_die_count():
    """21x21 grid with radius 9.8 → roughly 300–340 active dies."""
    from generator import generate_wafer
    df = generate_wafer('LOT001', 'W01', pattern='smiley', seed=0)
    assert 280 <= len(df) <= 360, f"Unexpected die count: {len(df)}"


def test_generate_wafer_no_duplicate_dies():
    from generator import generate_wafer
    df = generate_wafer('LOT001', 'W01', pattern='smiley', seed=0)
    assert not df.duplicated(['die_row', 'die_col']).any()


def test_generate_wafer_pass_fail_consistent_with_specs():
    """Pass dies must have all params in spec; fail dies must have at least one out."""
    from generator import generate_wafer, PARAMETERS
    df = generate_wafer('LOT001', 'W01', pattern='smiley', seed=0)
    for _, row in df.iterrows():
        all_in_spec = all(
            spec['lsl'] <= row[param] <= spec['usl']
            for param, spec in PARAMETERS.items()
        )
        assert row['pass_fail'] == all_in_spec, (
            f"Inconsistency at die ({row['die_row']},{row['die_col']})"
        )


def test_smiley_pattern_has_both_pass_and_fail():
    """Smiley face should have a mix of pass and fail dies."""
    from generator import generate_wafer
    df = generate_wafer('LOT001', 'W01', pattern='smiley', seed=0)
    assert df['pass_fail'].any()
    assert (~df['pass_fail']).any()


def test_generate_dataset_csv_columns():
    """CSV output must include all columns Spotfire needs."""
    from generator import generate_dataset
    df = generate_dataset()
    required = {'lot_id', 'wafer_id', 'die_row', 'die_col',
                'Vp', 'Idss', 'Gm', 'pass_fail'}
    assert required.issubset(df.columns)


def test_generate_dataset_reproducible():
    from generator import generate_dataset
    df1 = generate_dataset(seed=42)
    df2 = generate_dataset(seed=42)
    pd.testing.assert_frame_equal(df1, df2)
```

- [ ] **Step 2: Run tests — verify they fail**

```bash
pytest tests/test_generator.py -v
```

Expected: `ImportError: No module named 'generator'`

- [ ] **Step 3: Implement generator.py**

Create `generator.py`:

```python
"""
generator.py — Synthetic compound semiconductor wafer data with image patterns

Each wafer's pass/fail layout encodes a target image.
Fail dies have at least one parameter (Vp, Idss, or Gm) outside spec.
Pass dies have all parameters within spec.

PATTERNS available:
  'smiley'       — programmatic smiley face
  'python_logo'  — Python logo from bundled bitmap
  'claude_logo'  — Claude logo from bundled bitmap
  'csmantech'    — CS MANTECH logo from docs/cs-mantech-logo.png

Run this file directly to generate wafer_data.csv and preview images:
  python generator.py
"""
import numpy as np
import pandas as pd
from PIL import Image
import os

# ── Grid configuration ────────────────────────────────────────────────────
GRID_SIZE    = 21      # 21x21 die grid — large enough for recognizable logos
CENTER       = 10      # center die index (0-based)
WAFER_RADIUS = 9.8     # dies outside this radius from center are inactive

# ── Parameter specs ───────────────────────────────────────────────────────
# lsl/usl: engineering specification limits
# mean/std: typical process values for in-spec dies
PARAMETERS = {
    'Vp':   {'mean': -1.50, 'std': 0.07, 'lsl': -1.80, 'usl': -1.20},
    'Idss': {'mean': 100.0, 'std':  8.0, 'lsl':  70.0,  'usl': 130.0},
    'Gm':   {'mean': 200.0, 'std': 12.0, 'lsl': 160.0,  'usl': 240.0},
}


def _is_active(row: int, col: int) -> bool:
    """True if die (row, col) is inside the circular wafer boundary."""
    return (row - CENTER) ** 2 + (col - CENTER) ** 2 <= WAFER_RADIUS ** 2


# ── Image pattern loaders ─────────────────────────────────────────────────

def _threshold_image(img: Image.Image) -> np.ndarray:
    """
    Convert a PIL image to a boolean GRID_SIZE x GRID_SIZE array.
    Dark pixels (luminance < 128) → False (fail).
    Light pixels → True (pass).
    """
    gray    = img.convert('L')
    resized = gray.resize((GRID_SIZE, GRID_SIZE), Image.LANCZOS)
    arr     = np.array(resized)
    return arr >= 128  # True = pass (light), False = fail (dark)


def _smiley_pattern() -> np.ndarray:
    """
    Programmatic smiley face on a GRID_SIZE x GRID_SIZE boolean grid.
    True = pass (background), False = fail (face features).
    The face features are: two eyes and a curved smile arc.
    """
    grid = np.ones((GRID_SIZE, GRID_SIZE), dtype=bool)  # all pass by default
    c    = CENTER

    # Eyes: two 2x2 blocks slightly above center
    for dr in [-1, 0]:
        for eye_dc in [-3, 3]:
            r, col = c - 3 + dr, c + eye_dc
            if 0 <= r < GRID_SIZE and 0 <= col < GRID_SIZE:
                grid[r, col] = False

    # Smile: arc of fail dies below center
    for angle_deg in range(-60, 61, 12):
        angle = np.radians(angle_deg)
        r   = int(round(c + 3.5 * np.sin(abs(angle))))   # below center
        col = int(round(c + 3.5 * np.cos(angle - np.pi / 2)))
        if 0 <= r < GRID_SIZE and 0 <= col < GRID_SIZE:
            grid[r, col] = False

    return grid


def _load_image_pattern(image_path: str) -> np.ndarray:
    """Load a PNG/image file and convert to a boolean die grid."""
    img = Image.open(image_path)
    return _threshold_image(img)


# ── Built-in logo bitmaps (21x21, 0=fail, 1=pass) ────────────────────────
# Python logo: blue snake on light background — encoded as a compact bitmap
# '1' = pass (light/background), '0' = fail (dark/logo shape)
_PYTHON_LOGO_BITMAP = """
111111111111111111111
111111100000111111111
111111000000011111111
111110000000001111111
111100000000000111111
111100011000000111111
111100011100000111111
111110001111000011111
111111000111100011111
111111000001111001111
111111000000111101111
111111100000011111111
111111110000011111111
111111100000001111111
111111000000001111111
111110000000000111111
111100000000000011111
111100000000000011111
111100001110000011111
111110000000001111111
111111111111111111111
""".strip().splitlines()

_CLAUDE_LOGO_BITMAP = """
111111111111111111111
111111100000111111111
111110000000011111111
111100000000001111111
111000000000000011111
110000000000000001111
110000001100000001111
110000011110000001111
110000011110000001111
110000001100000001111
110000000000000001111
110000000000000001111
110000000000000001111
111000000000000011111
111100000000001111111
111110000000011111111
111111000000111111111
111111100001111111111
111111111111111111111
111111111111111111111
111111111111111111111
""".strip().splitlines()


def _bitmap_to_array(bitmap_lines: list) -> np.ndarray:
    """Convert a list of '0'/'1' strings to a boolean numpy array."""
    rows = []
    for line in bitmap_lines:
        row = [c == '1' for c in line.strip()]
        rows.append(row)
    arr = np.array(rows, dtype=bool)
    # Pad or crop to GRID_SIZE x GRID_SIZE
    out = np.ones((GRID_SIZE, GRID_SIZE), dtype=bool)
    h   = min(arr.shape[0], GRID_SIZE)
    w   = min(arr.shape[1], GRID_SIZE)
    out[:h, :w] = arr[:h, :w]
    return out


def get_pattern(pattern: str) -> np.ndarray:
    """
    Return a GRID_SIZE x GRID_SIZE boolean array for the requested pattern.
    True = pass (background/light), False = fail (logo features/dark).

    Available patterns: 'smiley', 'python_logo', 'claude_logo', 'csmantech'
    """
    if pattern == 'smiley':
        return _smiley_pattern()
    elif pattern == 'python_logo':
        return _bitmap_to_array(_PYTHON_LOGO_BITMAP)
    elif pattern == 'claude_logo':
        return _bitmap_to_array(_CLAUDE_LOGO_BITMAP)
    elif pattern == 'csmantech':
        logo_path = os.path.join(
            os.path.dirname(__file__), 'docs', 'cs-mantech-logo.png'
        )
        return _load_image_pattern(logo_path)
    else:
        raise ValueError(
            f"Unknown pattern '{pattern}'. "
            f"Choose from: smiley, python_logo, claude_logo, csmantech"
        )


# ── Wafer generation ──────────────────────────────────────────────────────

def generate_wafer(lot_id: str, wafer_id: str, pattern: str,
                   seed: int = None) -> pd.DataFrame:
    """
    Generate test data for one wafer.

    Pass/fail for each die is determined by the pattern image.
    Parameters (Vp, Idss, Gm) are generated to be consistent with pass/fail:
      - pass die: all three parameters within spec (mean ± natural variation)
      - fail die: one parameter randomly pushed outside spec limits

    This preserves physical realism while embedding a recognizable image.
    """
    rng          = np.random.default_rng(seed)
    pattern_grid = get_pattern(pattern)   # True = pass, False = fail
    records      = []

    for row in range(GRID_SIZE):
        for col in range(GRID_SIZE):
            if not _is_active(row, col):
                continue

            should_pass = bool(pattern_grid[row, col])
            record      = {
                'lot_id':   lot_id,
                'wafer_id': wafer_id,
                'die_row':  row,
                'die_col':  col,
            }

            if should_pass:
                # All parameters in spec — sample from truncated normal
                for param, spec in PARAMETERS.items():
                    # Sample until we get a value inside spec
                    for _ in range(20):
                        val = rng.normal(spec['mean'], spec['std'])
                        if spec['lsl'] <= val <= spec['usl']:
                            break
                    else:
                        val = spec['mean']   # fallback if truncation fails
                    record[param] = round(float(val), 3)
                record['pass_fail'] = True

            else:
                # At least one parameter out of spec
                # Generate all parameters normally, then force one out of spec
                for param, spec in PARAMETERS.items():
                    record[param] = round(float(rng.normal(spec['mean'], spec['std'])), 3)
                # Pick one parameter to push outside spec
                bad_param = rng.choice(list(PARAMETERS.keys()))
                spec      = PARAMETERS[bad_param]
                # Push to either the high or low side
                if rng.random() > 0.5:
                    record[bad_param] = round(float(rng.uniform(spec['usl'], spec['usl'] * 1.1)), 3)
                else:
                    record[bad_param] = round(float(rng.uniform(spec['lsl'] * 1.1, spec['lsl'])), 3)
                record['pass_fail'] = False

            records.append(record)

    return pd.DataFrame(records)


def generate_dataset(seed: int = 42) -> pd.DataFrame:
    """
    Generate a four-wafer dataset, one per pattern.
    Each wafer in LOT001 shows a different image in its pass/fail map.
    """
    wafers = [
        ('LOT001', 'W01', 'smiley'),
        ('LOT001', 'W02', 'python_logo'),
        ('LOT001', 'W03', 'claude_logo'),
        ('LOT001', 'W04', 'csmantech'),
    ]
    frames = []
    for i, (lot_id, wafer_id, pattern) in enumerate(wafers):
        frames.append(generate_wafer(lot_id, wafer_id, pattern, seed=seed + i))
    return pd.concat(frames, ignore_index=True)


# ── Preview generation ────────────────────────────────────────────────────

def save_preview(df_wafer: pd.DataFrame, pattern_name: str,
                 out_path: str) -> None:
    """Save a quick matplotlib preview of the wafermap pass/fail pattern."""
    import matplotlib.pyplot as plt
    import matplotlib.colors as mcolors

    grid  = np.full((GRID_SIZE, GRID_SIZE), np.nan)
    for _, row in df_wafer.iterrows():
        grid[int(row['die_row']), int(row['die_col'])] = float(row['pass_fail'])

    cmap = mcolors.LinearSegmentedColormap.from_list('pf', ['#d62728', '#2ca02c'], N=2)
    fig, ax = plt.subplots(figsize=(5, 5))
    ax.imshow(grid, cmap=cmap, vmin=0, vmax=1, origin='upper',
              interpolation='nearest')

    # Wafer boundary circle
    theta = np.linspace(0, 2 * np.pi, 200)
    ax.plot(CENTER + WAFER_RADIUS * np.cos(theta),
            CENTER + WAFER_RADIUS * np.sin(theta), 'k-', lw=1.5)

    ax.set_title(f'Wafer Map — {pattern_name}', fontsize=12, fontweight='bold')
    ax.set_xlabel('Die Column')
    ax.set_ylabel('Die Row')
    ax.set_aspect('equal')
    plt.tight_layout()
    plt.savefig(out_path, dpi=120, bbox_inches='tight')
    plt.close()
    print(f'Saved preview: {out_path}')


if __name__ == '__main__':
    import os

    # Generate full dataset
    df = generate_dataset()

    # Save CSV
    csv_path = os.path.join('data', 'wafer_data.csv')
    os.makedirs('data/previews', exist_ok=True)
    df.to_csv(csv_path, index=False)
    print(f'Saved: {csv_path}  ({len(df)} rows)')

    # Save per-wafer previews
    patterns = [('W01', 'smiley'), ('W02', 'python_logo'),
                ('W03', 'claude_logo'), ('W04', 'csmantech')]
    for wafer_id, pattern_name in patterns:
        wafer_df = df[df['wafer_id'] == wafer_id]
        out      = os.path.join('data', 'previews', f'{pattern_name}.png')
        save_preview(wafer_df, pattern_name, out)

    print('\nCSV columns (for Spotfire import):')
    print(list(df.columns))
    print('\nSample rows:')
    print(df.head(3).to_string(index=False))
```

- [ ] **Step 4: Run tests — verify they pass**

```bash
pytest tests/test_generator.py -v
```

Expected: All 8 tests PASS.

- [ ] **Step 5: Generate data and previews**

```bash
python generator.py
```

Expected output:
```
Saved: data/wafer_data.csv  (XXXX rows)
Saved preview: data/previews/smiley.png
Saved preview: data/previews/python_logo.png
Saved preview: data/previews/claude_logo.png
Saved preview: data/previews/csmantech.png

CSV columns (for Spotfire import):
['lot_id', 'wafer_id', 'die_row', 'die_col', 'Vp', 'Idss', 'Gm', 'pass_fail']
```

Open each preview image and verify the pattern is recognizable (it will be coarse
but should be clearly identifiable). If the CSManTech logo is unrecognizable,
adjust the threshold in `_threshold_image` (try `arr >= 100` or `arr >= 150`).

- [ ] **Step 6: Commit**

```bash
git add generator.py tests/test_generator.py data/wafer_data.csv data/previews/
git commit -m "feat: wafer data generator with image-pattern pass/fail maps"
```

---

## Phase 2 — Presentation Slides Foundation

### Task 3: Base PPTX from Qorvo Template

**Files:**
- Create: `slides/build_slides.py`
- Create: `slides/talk_draft.pptx`

Builds the initial slide deck with the talk structure pre-populated — title slide,
one slide per act, placeholder slides for demo screenshots. Content will be filled
in manually or in later iterations.

- [ ] **Step 1: Inspect the template to understand its layout indices**

```bash
python -c "
from pptx import Presentation
prs = Presentation('presentation/assets/pptx_template.pptx')
for i, layout in enumerate(prs.slide_layouts):
    print(f'Layout {i}: {layout.name}')
"
```

Note the layout indices for: title slide, content slide, section header, blank.
You will need these in Step 2.

- [ ] **Step 2: Implement slides/build_slides.py**

Create `slides/build_slides.py`:

```python
"""
build_slides.py — Generate the initial talk slide deck from Qorvo template

Run with:  python slides/build_slides.py
Output:    slides/talk_draft.pptx

This creates a skeleton deck with:
  - Title slide
  - One slide per act (placeholder content — fill in manually)
  - Demo placeholder slides (replace with screenshots after recording)
  - Final slide with QR code placeholder

IMPORTANT: After generating, open talk_draft.pptx in PowerPoint and:
  1. Verify branding/template applied correctly
  2. Fill in slide content per the talk design spec
  3. Replace [SCREENSHOT] placeholders with actual demo screenshots
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

TEMPLATE_PATH = os.path.join('docs', 'pptx_template.pptx')
OUTPUT_PATH   = os.path.join('slides', 'talk_draft.pptx')

# ── Slide content plan ────────────────────────────────────────────────────
# Each entry: (layout_index, title, body_lines)
# layout_index: check output of the inspection step above and update these
TITLE_LAYOUT   = 0   # UPDATE after inspecting template
CONTENT_LAYOUT = 1   # UPDATE after inspecting template
SECTION_LAYOUT = 2   # UPDATE after inspecting template

SLIDES = [
    # (layout, title, body)
    (TITLE_LAYOUT,
     'AI: Slop or Taking Our Jobs?',
     ['CS MANTECH 2026 Workshop',
      'From Data to Decisions',
      '[Your Name] — [Your Title] — Qorvo']),

    (SECTION_LAYOUT,
     'Act 1 — Hook',
     ['5 minutes']),

    (CONTENT_LAYOUT,
     'Two Questions',
     ['How many of you have read a headline saying AI is going to take your job?',
      '',
      'How many of you have tried an AI tool and thought — this is slop?']),

    (CONTENT_LAYOUT,
     "One engineer's field report from the fab floor",
     ["I'm not here to tell you AI is magic.",
      "I'm not here to sell you anything.",
      "Here's what I actually found out."]),

    (SECTION_LAYOUT,
     'Act 2 — We\'ve Been Here Before',
     ['10 minutes']),

    (CONTENT_LAYOUT,
     'The Same Fear, A Different Tool',
     ['When MES, SPC, and BI tools arrived on the fab floor:',
      '  → Same fears. Would it replace the engineer?',
      '  → It didn\'t. It raised the ceiling on what one engineer could do.',
      '',
      'AI is that pattern again. Much larger capability jump.']),

    (CONTENT_LAYOUT,
     'The On-Ramp',
     ['Not a new platform to learn.',
      'Not a rip-and-replace of your existing stack.',
      '',
      'Something you already have:',
      '  Your dashboards.']),

    (SECTION_LAYOUT,
     'Act 3 — The Bridge',
     ['5 minutes']),

    (CONTENT_LAYOUT,
     'Why Port a Dashboard?',
     ['Portability   — A web app is a URL. Works anywhere, on any device.',
      '',
      'Extensibility — Connect to live data, trigger actions, integrate systems.',
      '',
      'Transparency  — Plain, readable Python. Every line inspectable.',
      '',
      'You are not throwing away your BI work. You are promoting it.']),

    (SECTION_LAYOUT,
     'Act 4 — The Demo',
     ['20 minutes']),

    (CONTENT_LAYOUT,
     'Part 1: The Source Dashboard',
     ['[SCREENSHOT: Spotfire wafermap dashboard]',
      '',
      'Die-level yield map | Cpk summary | SPC control chart',
      '',
      'Real CS manufacturing data. Familiar territory.']),

    (CONTENT_LAYOUT,
     'Part 2: The Claude Interaction',
     ['[SCREENSHOT: Prompt being typed into Claude]',
      '',
      '"Comment every section in plain English — explain what it does',
      ' and why, as if the reader has never written Python before."']),

    (CONTENT_LAYOUT,
     'The Code Claude Produces',
     ['[SCREENSHOT: Heavily commented Python code]',
      '',
      'Plain Python. Every section explained.',
      'You can read it. You can modify it. No black box.']),

    (CONTENT_LAYOUT,
     'Part 3: The Result',
     ['[SCREENSHOT: Dash web app side by side with Spotfire dashboard]',
      '',
      'Same data. Same insights.',
      'Runs in a browser. Shareable as a URL.']),

    (SECTION_LAYOUT,
     'Act 5 — The Art of the Possible',
     ['10 minutes']),

    (CONTENT_LAYOUT,
     'This Was One Dashboard',
     ['One engineer. One session.',
      '',
      'Now scale the pattern:',
      '  → Full dashboard library → shared, version-controlled analytics layer',
      '  → Connect to live data pipelines → always current',
      '  → Connect to downstream systems → from insight to action']),

    (CONTENT_LAYOUT,
     'Where This Leads',
     ['This talk is the entry point.',
      '',
      'Abeer Singhal showed you the destination: agentic, autonomous action.',
      'Kari and Chandhana will show you the architecture behind it.',
      '',
      'The step between "dashboard" and "autonomous system" starts here.']),

    (CONTENT_LAYOUT,
     'The Call to Action',
     ['Some of you are ready to try this today.',
      '',
      'Others need to navigate your company\'s AI governance first.',
      'That is the right call.',
      '',
      'Either way — knowing what\'s possible helps you have that',
      'internal conversation from an informed position.',
      '',
      'Pick one dashboard. When the time is right, try it.']),

    (CONTENT_LAYOUT,
     'Take This With You',
     ['[QR CODE PLACEHOLDER]',
      '',
      'Prompt template for porting your own dashboards:',
      'github.com/[your-handle]/csmantech-2026',
      '',
      'Questions?']),
]


def build():
    os.makedirs('slides', exist_ok=True)
    prs = Presentation(TEMPLATE_PATH)

    for layout_idx, title_text, body_lines in SLIDES:
        layout = prs.slide_layouts[layout_idx]
        slide  = prs.slides.add_slide(layout)

        # Set title if a title placeholder exists
        if slide.shapes.title:
            slide.shapes.title.text = title_text

        # Set body content in the first body placeholder found
        body_ph = next(
            (ph for ph in slide.placeholders if ph.placeholder_format.idx != 0),
            None,
        )
        if body_ph and body_lines:
            tf = body_ph.text_frame
            tf.clear()
            for i, line in enumerate(body_lines):
                if i == 0:
                    tf.paragraphs[0].text = line
                else:
                    p = tf.add_paragraph()
                    p.text = line

    prs.save(OUTPUT_PATH)
    print(f'Saved: {OUTPUT_PATH}  ({len(SLIDES)} slides)')


if __name__ == '__main__':
    build()
```

- [ ] **Step 3: Run and verify**

```bash
python slides/build_slides.py
```

Expected: `Saved: slides/talk_draft.pptx  (19 slides)`

Open in PowerPoint. Verify:
- Qorvo branding and template styling applied
- All 19 slides present with correct titles
- `[SCREENSHOT]` and `[QR CODE PLACEHOLDER]` placeholders visible in demo slides

If layout indices are wrong (content appears on wrong slide areas), update
`TITLE_LAYOUT`, `CONTENT_LAYOUT`, `SECTION_LAYOUT` constants and re-run.

- [ ] **Step 4: Commit**

```bash
git add slides/build_slides.py slides/talk_draft.pptx
git commit -m "feat: initial talk slide deck from Qorvo template"
```

---

## Phase 3 — Instruction Set Draft

### Task 4: Initial Claude Prompt Template

**Files:**
- Create: `instruction_set/prompt_template.md`
- Create: `instruction_set/CHANGELOG.md`

This is **version 1** — a starting point, not the final version.
It will be revised after the Spotfire dashboard is built (Phase 4) and
tested in the validation loop (Phases 5–6).

- [ ] **Step 1: Create instruction_set/CHANGELOG.md**

```markdown
# Instruction Set Changelog

## v1 — Initial draft (2026-04-13)
- Created before Spotfire dashboard was built
- Structure based on known dashboard components: wafermap, SPC, Cpk table
- Needs testing against actual dashboard screenshots

## v2 — (date TBD)
- Updated after first test attempt
- [Notes on what was changed and why]
```

- [ ] **Step 2: Create instruction_set/prompt_template.md**

```markdown
# Dashboard Porting Prompt Template — v1

**Use with Claude to port a BI dashboard to a Plotly Dash web application.**

Presented at CS MANTECH 2026 — *From Data to Decisions*
Source: github.com/[your-handle]/csmantech-2026

---

## How to Use

1. Open Claude (claude.ai or your organization's approved AI tool)
2. Replace all `[BRACKETED SECTIONS]` with your dashboard details
3. Paste the complete prompt below into Claude
4. Review every line of the generated code before running it
5. Install: `pip install dash plotly pandas`
6. Run: `python app.py` → open `http://127.0.0.1:8050`

---

## The Prompt

---

I want to port a BI dashboard to a Plotly Dash web application.

**Dashboard description:**
[Describe each panel clearly. Be specific about what data is shown,
how it is colored, what axes mean, and what filters exist. Example:]

> Panel 1 — Wafermap: A 2D grid showing semiconductor wafer dies
> colored green (pass) or red (fail) based on whether all measured
> parameters are within specification. Hovering over a die shows its
> coordinates and measured parameter values.
>
> Panel 2 — SPC Chart: A line chart showing the mean value of [parameter]
> per wafer across the lot. Includes horizontal reference lines for:
> mean (green), UCL/LCL (red dashed, ±3σ from moving range), and
> USL/LSL (orange dotted, engineering spec limits).
>
> Panel 3 — Cpk Table: A summary table with one row per measured parameter.
> Columns: Parameter, N, Mean, Std Dev, LSL, USL, Cpk.
> Cpk values below 1.0 highlighted red; above 1.33 highlighted green.

**The data (CSV format):**
The data is a CSV file with these columns:

| Column     | Type    | Description |
|------------|---------|-------------|
| lot_id     | string  | Lot identifier (e.g., 'LOT001') |
| wafer_id   | string  | Wafer identifier within lot (e.g., 'W01') |
| die_row    | integer | Row position of die on wafer grid (0-based) |
| die_col    | integer | Column position of die on wafer grid (0-based) |
| Vp         | float   | Pinch-off voltage (V). Spec: LSL=-1.80, USL=-1.20 |
| Idss       | float   | Drain saturation current (mA). Spec: LSL=70, USL=130 |
| Gm         | float   | Transconductance (mS/mm). Spec: LSL=160, USL=240 |
| pass_fail  | boolean | True if all parameters within spec, False otherwise |

Load from: `data/wafer_data.csv`

**Filters and interactivity:**
- Dropdown: select lot (updates wafer dropdown)
- Dropdown: select wafer (updates wafermap and Cpk table)
- Dropdown: select map parameter (pass_fail, Vp, Idss, or Gm)
- SPC chart always shows the full selected lot (all wafers as trend)
- Wafermap and Cpk table show only the selected wafer

**Please generate:**

1. A complete, runnable Plotly Dash application as `app.py`
2. A `requirements.txt` with all dependencies
3. **Comment every section of the code in plain English** — explain
   what each block does AND why it is written that way, as if the
   reader has never written Python before
4. For every significant design decision, add an inline comment
   explaining what alternatives exist and why you chose this approach
5. After the code, write a plain-English summary (no Python syntax)
   of what each function does

---

## Reviewing the Output

Before running the generated code:

- [ ] Column names match your actual data columns exactly
- [ ] Spec limits (LSL/USL) match your actual parameter specs
- [ ] Wafer grid size matches your data (check max die_row and die_col values)
- [ ] Dropdown options are populated from your actual data, not hardcoded
- [ ] Cpk formula: `min((USL-mean)/(3*std), (mean-LSL)/(3*std))`
- [ ] SPC control limits use I-MR method: UCL/LCL = mean ± 3 × (MR_bar / 1.128)
- [ ] No hardcoded file paths that need updating for your environment

---

## If Something Doesn't Look Right

Tell Claude specifically what is wrong:

> "The wafermap shows all dies as the same color. My pass_fail column
> contains True/False but the colorscale expects 0/1. Fix the color mapping."

Specific feedback gets better results than "it doesn't work."

---

## Notes

- Generated code is plain Python — read, modify, and validate every line
- The app runs on your local machine — no data leaves your network
- Test with a small data subset before connecting your full dataset
- Treat the first output as a starting point, not a finished product
- Claude may need one or two follow-up corrections — this is normal

---

*Template version: v1 — see CHANGELOG.md for revision history*
*Verify all generated code before using in production*
```

- [ ] **Step 3: Commit**

```bash
git add instruction_set/prompt_template.md instruction_set/CHANGELOG.md
git commit -m "docs: initial Claude dashboard porting prompt template v1"
```

---

## Phase 4 — Manual Spotfire Dashboard (User)

**This phase is done by the speaker, not automated.**

### What to build in Spotfire

Using `data/wafer_data.csv` as the data source, build a dashboard with:

1. **Wafermap panel** — die grid colored by pass/fail (green/red). Configure die_row
   on Y axis, die_col on X axis. Use marking/filtering by lot and wafer.
2. **SPC chart** — per-wafer mean of Vp (or chosen parameter) across the lot.
   Add reference lines for mean, UCL, LCL, USL, LSL.
3. **Cpk table** — calculated summary per parameter: N, mean, std, LSL, USL, Cpk.
4. **Filters** — lot selector and wafer selector linked to all panels.

### Deliverables before Phase 5

- [ ] Spotfire dashboard built and working against `data/wafer_data.csv`
- [ ] At least 2 screenshots saved to `docs/spotfire_screenshots/`:
  - `dashboard_overview.png` — full dashboard with smiley face wafer selected
  - `dashboard_csmantech.png` — CSManTech logo wafer selected
- [ ] Note any differences between what you built and what the instruction set describes
  (those differences will inform the first instruction set revision)

---

## Phase 5–6 — Instruction Validation Loop

The goal: the prompt template produces a working, well-commented Dash app
**in a single Claude interaction**, with no manual code fixes required.

### What "working" means

- App launches with `python app.py` without errors
- Wafermap renders with correct red/green die coloring
- Switching wafer dropdown updates the wafermap and Cpk table
- SPC chart shows per-wafer trend with control limit lines
- Cpk table shows three rows with conditional color formatting
- Code comments are readable and accurate — a non-programmer could follow them

### The Loop

```
┌─────────────────────────────────────────────────────────────────┐
│  Start of each iteration:                                        │
│    - Current version of prompt_template.md                       │
│    - Spotfire dashboard screenshots                              │
│                                                                  │
│  Step A: Attempt                                                 │
│    Paste prompt_template.md into Claude (claude.ai)             │
│    Attach dashboard screenshots if Claude supports image input   │
│    Save the full response to instruction_set/attempts/vN/        │
│                                                                  │
│  Step B: Evaluate                                                │
│    Run the generated app.py                                      │
│    Check against the "working" criteria above                    │
│    Note every failure mode — be specific                         │
│                                                                  │
│  Step C: Diagnose                                                │
│    For each failure: is it an ambiguous instruction?             │
│    A missing detail? A wrong assumption?                         │
│    Map each failure to a specific fix in prompt_template.md      │
│                                                                  │
│  Step D: Revise                                                  │
│    Update prompt_template.md with targeted fixes                 │
│    Add entry to CHANGELOG.md                                     │
│    Commit the revision                                           │
│                                                                  │
│  → Repeat until Step B passes all criteria                       │
│  → Cap at 5 iterations; if not converged, simplify the scope     │
└─────────────────────────────────────────────────────────────────┘
```

### Task 5: Attempt Structure

For each iteration, save outputs to `instruction_set/attempts/vN/` where N is
the iteration number:

```
instruction_set/attempts/
├── v1/
│   ├── app.py          # Claude's generated code, unmodified
│   ├── requirements.txt
│   └── notes.md        # What worked, what failed, what to fix
├── v2/
│   └── ...
```

### Evaluation Criteria Checklist (run after each attempt)

- [ ] `python app.py` starts without error
- [ ] Wafermap visible and colored correctly at `http://127.0.0.1:8050`
- [ ] Lot dropdown populated from data (not hardcoded)
- [ ] Changing wafer updates wafermap
- [ ] Changing map parameter updates wafermap color scale
- [ ] SPC chart shows correct parameter with UCL/LCL lines
- [ ] Cpk table shows 3 rows with conditional formatting
- [ ] Code comments explain each section in plain English
- [ ] No unexplained magic numbers or hardcoded values without comments

### Task 6: Revision Guidelines

Common failure patterns and how to fix them in the prompt:

| Failure | Likely cause | Fix in prompt |
|---------|-------------|---------------|
| Wrong colorscale (all same color) | pass_fail True/False not mapped to 0/1 | Add explicit note: "pass_fail column contains Python booleans (True/False), which must be cast to float (1.0/0.0) for Plotly colorscales" |
| Wafer grid wrong size | Claude guessing grid dimensions | Add: "The wafer grid is 21×21 (die_row 0–20, die_col 0–20). Only dies within a circle of radius 9.8 from center (10,10) are active." |
| SPC uses wrong formula | Ambiguous "control limits" instruction | Add: the exact I-MR formula with d2=1.128 |
| Dropdown options hardcoded | Claude not reading from data | Add: "Dropdown options must be populated dynamically from unique values in the dataset, never hardcoded" |
| Comments are generic | Instruction too vague | Add example: show a snippet of what a well-commented section looks like |

---

## Phase 7 — Demo Recording

**Once Phase 6 converges** (instruction set produces a working app in one shot),
record the demo video for use in the presentation.

### Task 7: Recording Checklist

- [ ] Clean browser tab open at claude.ai (logged in, no prior conversation)
- [ ] `data/wafer_data.csv` accessible on local machine
- [ ] A clean directory ready for the generated code (e.g., `demo_run/`)
- [ ] Screen recording software running (Camtasia, OBS, or similar)
- [ ] Terminal open and ready: `cd demo_run && pip install dash plotly pandas`

### Recording Script

**What to show (in order):**

1. **(~30 sec)** The Spotfire dashboard screenshot — "this is what we're starting with"
2. **(~60 sec)** Open Claude, paste the prompt template — read the key sections aloud,
   pause on the "comment every section" instruction
3. **(~90 sec)** Claude generates the code — let it run, scroll through to show the
   comments; read a commented section aloud: *"Here's what that looks like..."*
4. **(~30 sec)** Show the prompt template briefly — "this is what you're taking home"
5. **(~60 sec)** Paste the code into a file, run `python app.py`, open the browser
6. **(~90 sec)** Walk through the running app — switch lots, switch wafers, switch
   parameters, show the SPC chart, show the Cpk table
7. **(~30 sec)** Side-by-side: Spotfire screenshot vs. running Dash app

**Total target: ~7 minutes of raw recording** (will be edited down for the 20-min slot)

### Post-recording

- [ ] Save raw recording to `demo/recording_raw.mp4`
- [ ] Take screenshots of key moments:
  - Prompt being typed
  - Generated commented code
  - Running Dash app (wafermap visible)
  - Side-by-side comparison
- [ ] Save screenshots to `docs/demo_screenshots/`
- [ ] Update `[SCREENSHOT]` placeholders in `slides/talk_draft.pptx`

---

## Phase 8 — Finalize

### Task 8: GitHub Release and QR Code

- [ ] Create GitHub repository: `csmantech-2026`
- [ ] Add `instruction_set/prompt_template.md` to the repo README
- [ ] Add final `wafer_data.csv` to the repo (or a small sample)
- [ ] Tag a release: `v1.0-csmantech-2026`
- [ ] Generate QR code for the repo URL → save to `docs/qr_code.png`
- [ ] Add QR code to the final slide in `slides/talk_draft.pptx`
- [ ] Update the "Take This With You" slide with the real GitHub URL

### Task 9: Slide Review Pass

Open `slides/talk_draft.pptx` and verify:

- [ ] All `[SCREENSHOT]` placeholders replaced with actual screenshots
- [ ] QR code and GitHub URL on final slide
- [ ] "One engineer's field report from the fab floor" in Act 1 hook slide
- [ ] No claims about cost savings (portability/extensibility/transparency only)
- [ ] Call to action includes the governance caveat
- [ ] Timing: each act section slide shows the time allocation

---

## Open Items From Spec

- [ ] Confirm the "why silly images" one-liner for when the audience asks
  (suggested: *"Synthetic data — no IP concerns. And you'll spot the pattern instantly,
  which is the point: the wafermap is a powerful communication tool."*)
- [ ] Confirm GitHub handle / repo URL before finalizing slides
- [ ] Prepare written answers for Q&A anticipated questions (in spec)
- [ ] Verify company AI governance guidance for the call-to-action caveat wording
```
