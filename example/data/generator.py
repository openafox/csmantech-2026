"""
generator.py — Synthetic compound semiconductor wafer data with artistic patterns

Generates a 2-lot, 10-wafer dataset where each wafer's layout encodes a
recognizable image (logo, symbol, or drawing) in its die-level test results.

Grid: 53x53 dies, center=(26,26), circular wafer boundary at radius 25.5
Active die count: ~2040 dies per wafer

Two render modes:
  binary  — dark pixels in the pattern image become fail dies (one parameter
             forced outside spec). Light pixels become pass dies.
             Used for: smiley, heart, question_mark, pi

  heatmap — pixel brightness is mapped linearly to a parameter value.
             Dark pixels map below LSL (fails), bright pixels stay within spec.
             Other parameters always within spec. Yield ~85–95%.
             Used for: logo images (csmantech, spotfire, python, claude, qorvo, databricks)

Run directly to generate data/wafer_data.csv and data/previews/*.png:
    python generator.py

Output format (long / tidy):
  One row per die per test parameter — three rows per active die.
  Columns: lot_id, wafer_id, die_row, die_col, test_name, value, lsl, usl

Domain vocabulary:
  Wafer   — circular GaAs substrate, divided into a grid of rectangular dies
  Die     — one chip, identified by (die_row, die_col); receives pass or fail
  Lot     — batch of wafers processed together
  Vp      — pinch-off voltage (V);       spec: lsl=-1.68, usl=-1.26
  Idss    — drain saturation current (mA); spec: lsl=70,   usl=124
  Gm      — transconductance (mS/mm);    spec: lsl=164,   usl=260
  pass_fail — True if ALL parameters within spec for this die
"""

import os
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw

# ── Grid configuration ────────────────────────────────────────────────────
GRID_SIZE    = 53     # 53×53 die positions
CENTER       = 26     # center index (row=26, col=26)
WAFER_RADIUS = 25.5   # dies outside this radius from center are inactive

# ── Parameter specifications ──────────────────────────────────────────────
# Specs are intentionally asymmetric: LSL and USL sit at different sigma
# distances from the mean so that Cpu ≠ Cpl (a more realistic process).
# Capability targets: Cpk 1.5–2.5 (controlled process).
#   Vp:   Cpl=1.50, Cpu=2.00, Cpk=1.50
#   Idss: Cpl=2.00, Cpu=1.60, Cpk=1.60
#   Gm:   Cpl=1.50, Cpu=2.50, Cpk=1.50
PARAMETERS = {
    'Vp':   {'mean': -1.50, 'std': 0.04, 'lsl': -1.68, 'usl': -1.26},
    'Idss': {'mean': 100.0, 'std':  5.0, 'lsl':  70.0,  'usl': 124.0},
    'Gm':   {'mean': 200.0, 'std':  8.0, 'lsl': 164.0,  'usl': 260.0},
}

# ── Lot / wafer / pattern assignments ────────────────────────────────────
# (lot_id, wafer_id, pattern_name, mode, heatmap_param)
# heatmap_param only used when mode='heatmap'
LOT_WAFER_PATTERNS = [
    ('LOT001', 'W01', 'smiley',          'binary',  'Vp'),
    ('LOT001', 'W02', 'heart',           'binary',  'Vp'),
    ('LOT001', 'W03', 'question_mark',   'binary',  'Vp'),
    ('LOT001', 'W04', 'pi',              'binary',  'Vp'),
    ('LOT001', 'W05', 'csmantech',       'heatmap', 'Vp'),
    ('LOT002', 'W01', 'spotfire_logo',   'heatmap', 'Idss'),
    ('LOT002', 'W02', 'python_logo',     'heatmap', 'Gm'),
    ('LOT002', 'W03', 'claude_logo',     'heatmap', 'Vp'),
    ('LOT002', 'W04', 'qorvo_logo',      'heatmap', 'Idss'),
    ('LOT002', 'W05', 'databricks_logo', 'heatmap', 'Gm'),
]

DATA_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(os.path.dirname(DATA_DIR), 'assets')


# ── Programmatic pattern drawers ──────────────────────────────────────────
# Each returns a GRID_SIZE×GRID_SIZE grayscale PIL Image (mode 'L').
# Convention: 0=black (dark feature / fail), 255=white (background / pass).

def _canvas() -> Image.Image:
    """Blank white canvas at grid resolution."""
    return Image.new('L', (GRID_SIZE, GRID_SIZE), 255)


def _draw_smiley() -> Image.Image:
    img = _canvas()
    d   = ImageDraw.Draw(img)
    c   = CENTER  # 26

    # Eyes — two filled circles, symmetric about center column
    for ex in [c - 9, c + 9]:
        d.ellipse([ex - 3, c - 9 - 3, ex + 3, c - 9 + 3], fill=0)

    # Smile — arc through the bottom of the face
    # PIL arc: bounding box defines the ellipse; start/end in degrees clockwise from 3 o'clock
    # start=20, end=160 passes through 90° (bottom of bbox) → a downward smile curve
    d.arc([c - 14, c - 8, c + 14, c + 10], start=20, end=160, fill=0, width=4)

    return img


def _draw_heart() -> Image.Image:
    img = _canvas()
    d   = ImageDraw.Draw(img)

    # Parametric heart curve
    # x = 16·sin(t)³,  y = 13·cos(t) − 5·cos(2t) − 2·cos(3t) − cos(4t)
    # y is negated because PIL's y-axis increases downward
    t     = np.linspace(0, 2 * np.pi, 400)
    x_raw =  16 * np.sin(t) ** 3
    y_raw = -(13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t))

    # Scale so the heart fills ~75% of the wafer active area
    span  = max(x_raw.max() - x_raw.min(), y_raw.max() - y_raw.min())
    scale = (GRID_SIZE * 0.72) / span
    x = x_raw * scale + CENTER
    y = y_raw * scale + CENTER + 2   # shift slightly down to center visually

    d.polygon(list(zip(x.tolist(), y.tolist())), fill=0)
    return img


def _draw_question_mark() -> Image.Image:
    img = _canvas()
    d   = ImageDraw.Draw(img)
    c   = CENTER
    lw  = 5

    # Top arc of the curl (upper half circle, opening downward)
    # Arc from ~210° to ~90° draws the top curve of the ?
    d.arc([c - 11, c - 20, c + 11, c + 2], start=210, end=70, fill=0, width=lw)

    # Vertical stroke curving down from the arc
    d.line([c + 11, c - 9, c + 5, c + 4],  fill=0, width=lw)
    d.line([c + 5,  c + 4, c,     c + 10], fill=0, width=lw)

    # Dot at the bottom
    r = 3
    d.ellipse([c - r, c + 15 - r, c + r, c + 15 + r], fill=0)

    return img


def _draw_pi() -> Image.Image:
    img = _canvas()
    d   = ImageDraw.Draw(img)
    c   = CENTER
    lw  = 5

    # Horizontal bar across top
    d.line([c - 17, c - 13, c + 17, c - 13], fill=0, width=lw)

    # Left vertical leg with small outward curve at bottom
    d.line([c - 10, c - 13, c - 10, c + 12], fill=0, width=lw)
    d.arc([c - 17, c + 8, c - 3, c + 18], start=0, end=90, fill=0, width=lw)

    # Right vertical leg with small outward curve at bottom
    d.line([c + 6, c - 13, c + 6, c + 12], fill=0, width=lw)
    d.arc([c, c + 8, c + 14, c + 18], start=0, end=90, fill=0, width=lw)

    return img


def _draw_python_logo() -> Image.Image:
    """
    Simplified Python logo: two interlocking rounded shapes
    representing the two snake bodies (one upper-left, one lower-right).
    Rendered in two shades of gray so the heatmap shows two tones.
    """
    img = _canvas()
    d   = ImageDraw.Draw(img)
    c   = CENTER

    # Upper snake body (darker shade)
    d.rounded_rectangle([c - 15, c - 20, c + 3, c + 2],  radius=7, fill=50)
    # Lower snake body (lighter shade)
    d.rounded_rectangle([c - 3,  c - 2,  c + 15, c + 20], radius=7, fill=140)

    # Head bump on upper snake (top-right)
    d.ellipse([c - 2, c - 22, c + 8, c - 12], fill=30)
    # Head bump on lower snake (bottom-left)
    d.ellipse([c - 8, c + 12, c + 2, c + 22], fill=120)

    # Connecting eye dots
    d.ellipse([c - 6, c - 16, c - 2, c - 12], fill=200)  # upper snake eye
    d.ellipse([c + 2, c + 12, c + 6, c + 16], fill=220)  # lower snake eye

    return img


def _draw_claude_logo() -> Image.Image:
    """
    Anthropic / Claude logo: a C arc representing the Claude brand mark.
    Thin stroke keeps dark-pixel coverage low (~15%) so heatmap yield stays ~85%.
    """
    img = _canvas()
    d   = ImageDraw.Draw(img)
    c   = CENTER

    # Single C arc, opening faces right; width=5 keeps coverage ~15% of active area
    d.arc([c - 18, c - 18, c + 18, c + 18], start=50, end=310, fill=0, width=5)

    return img


def _draw_databricks_logo() -> Image.Image:
    """
    Simplified Databricks logo: the letter D as a thin outline —
    vertical bar on the left, curved arc on the right, horizontal
    connectors top and bottom.  Outline-only keeps dark-pixel coverage
    low (~15%) so heatmap yield stays ~85%.
    """
    img = _canvas()
    d   = ImageDraw.Draw(img)
    c   = CENTER
    lw  = 3

    # Vertical left stroke of the D
    d.rectangle([c - 13, c - 16, c - 11, c + 16], fill=0)

    # Curved right side of the D (arc from 12-o'clock to 6-o'clock, going right)
    d.arc([c - 13, c - 16, c + 14, c + 16], start=270, end=90, fill=0, width=lw)

    # Top and bottom horizontal connectors joining the bar to the arc
    d.line([c - 11, c - 16, c - 3, c - 16], fill=0, width=lw)
    d.line([c - 11, c + 16, c - 3, c + 16], fill=0, width=lw)

    return img


# ── Image file loader ─────────────────────────────────────────────────────

_IMAGE_FILES = {
    'csmantech':       os.path.join(ASSETS_DIR, 'cs-mantech-logo.png'),
    'spotfire_logo':   os.path.join(ASSETS_DIR, 'spotfire_logo.png'),
    'qorvo_logo':      os.path.join(ASSETS_DIR, 'QORVO.png'),
    'claude_logo':     os.path.join(ASSETS_DIR, 'claude.png'),
    'databricks_logo': os.path.join(ASSETS_DIR, 'Databricks.png'),
    'python_logo':     os.path.join(ASSETS_DIR, 'Python.png'),
}

_PROGRAMMATIC = {
    'smiley':        _draw_smiley,
    'heart':         _draw_heart,
    'question_mark': _draw_question_mark,
    'pi':            _draw_pi,
}

# Optional crop + pad per image pattern.
# Tuple: (left, upper, right, lower, pad_fraction)
#   left/upper/right/lower — crop box as fractions of (width, height)
#   pad_fraction           — white border to add on all four sides as a
#                            fraction of the cropped image's larger dimension;
#                            0.0 means no padding.
# Applied after RGBA compositing but before greyscale resize so the full
# GRID_SIZE resolution goes to the region of interest.
_IMAGE_CROPS = {
    'qorvo_logo': (0.0, 0.0, 1.0, 1.0, 0.35),   # full image + white border to shrink Q on wafer
}


def _get_image(pattern: str) -> Image.Image:
    """
    Return a GRID_SIZE×GRID_SIZE grayscale (mode 'L') PIL Image for the pattern.
    0 = black (dark feature), 255 = white (background).

    RGBA/palette PNGs are composited onto a white background before conversion
    so that transparent areas become white (pass) rather than black (fail).
    """
    if pattern in _IMAGE_FILES:
        path = _IMAGE_FILES[pattern]
        img  = Image.open(path)
        # Composite onto white before greyscale conversion — direct .convert('L')
        # on an RGBA image maps transparent pixels to black (0), which makes every
        # transparent die fail.
        if img.mode in ('RGBA', 'LA', 'P'):
            img_rgba = img.convert('RGBA')
            bg = Image.new('RGB', img_rgba.size, (255, 255, 255))
            bg.paste(img_rgba, mask=img_rgba.split()[3])   # alpha as mask
            img = bg
        img = img.convert('L')
        # Apply optional crop + padding before resize so the full grid resolution
        # is used for the region of interest (e.g. isolating a glyph from a
        # wordmark and giving it white breathing room on all sides).
        if pattern in _IMAGE_CROPS:
            l_f, u_f, r_f, b_f, pad_f = _IMAGE_CROPS[pattern]
            w, h = img.size
            img = img.crop((int(l_f * w), int(u_f * h), int(r_f * w), int(b_f * h)))
            if pad_f > 0.0:
                cw, ch = img.size
                pad = int(max(cw, ch) * pad_f)
                padded = Image.new('L', (cw + 2 * pad, ch + 2 * pad), 255)
                padded.paste(img, (pad, pad))
                img = padded
        return img.resize((GRID_SIZE, GRID_SIZE), Image.LANCZOS)
    elif pattern in _PROGRAMMATIC:
        return _PROGRAMMATIC[pattern]()
    else:
        raise ValueError(
            f"Unknown pattern '{pattern}'. "
            f"Available: {sorted(list(_IMAGE_FILES) + list(_PROGRAMMATIC))}"
        )


# ── Pixel → parameter mapping (heatmap mode) ─────────────────────────────

def _pixel_to_param(pixel: float, spec: dict, fail_fraction: float) -> float:
    """
    Map pixel brightness (0–255) to a parameter value.

    The mapping extends slightly below LSL (to catch dark pixels as fails)
    and stops 3 × noise_std below USL (a guard band so that the Gaussian
    noise added in generate_wafer rarely pushes a bright pixel above USL).

    fail_fraction=0.15, noise=0.12·std means:
      pixel 0   → lsl − 0.15·range          (below LSL, fail)
      pixel 255 → usl − 3 × 0.12·std        (well within spec, pass)

    Break-even brightness (pass/fail threshold):
      pixel_thresh = 255 × fail_fraction / (1 + fail_fraction)
      With fail_fraction=0.15 → pixel_thresh ≈ 33

    Typical yield for heatmap wafers: 85–100% depending on image content.
    """
    lsl          = spec['lsl']
    usl          = spec['usl']
    extended_lsl = lsl - fail_fraction * (usl - lsl)
    # Guard: keep max mapped value 3 σ_noise below USL so positive noise
    # virtually never produces an upper-spec exceedance.
    guard_usl    = usl - 3.0 * spec['std'] * 0.12
    return extended_lsl + (pixel / 255.0) * (guard_usl - extended_lsl)


# ── In-spec parameter sampler ─────────────────────────────────────────────

def _sample_in_spec(rng, spec: dict) -> float:
    """Sample a parameter value that is guaranteed to be within spec."""
    for _ in range(30):
        val = rng.normal(spec['mean'], spec['std'])
        if spec['lsl'] <= val <= spec['usl']:
            return round(float(val), 3)
    return round(float(spec['mean']), 3)   # fallback: return nominal


# ── Wafer generation ──────────────────────────────────────────────────────

def generate_wafer(
    lot_id:        str,
    wafer_id:      str,
    pattern:       str,
    mode:          str,
    heatmap_param: str   = 'Vp',
    seed:          int   = None,
    fail_fraction: float = 0.15,
) -> pd.DataFrame:
    """
    Generate die-level test data for one wafer in long (tidy) format.

    Returns one row per die per test parameter — three rows per active die.
    Columns: lot_id, wafer_id, die_row, die_col, test_name, value, lsl, usl

    Binary mode:
      Dark pixels (brightness < 128) → fail die. One parameter is pushed
      outside spec; others are generated normally within spec.
      Light pixels → pass die. All parameters within spec.

    Heatmap mode:
      Pixel brightness maps to heatmap_param via _pixel_to_param().
      Dark pixels produce values below LSL (fail). All other parameters
      are always within spec. pass_fail = heatmap_param in [lsl, usl].
      A small amount of noise is added to the mapped value for realism.
    """
    rng     = np.random.default_rng(seed)
    img_arr = np.array(_get_image(pattern), dtype=float)   # (GRID_SIZE, GRID_SIZE)

    if mode == 'heatmap':
        # Per-image normalisation: stretch the active-die pixel range to [0, 255].
        # Images whose pixels all sit in a bright band (e.g. logo on white canvas
        # with min ~130) would otherwise produce no fails.  After normalisation the
        # darkest active pixel → 0 (fail) and the brightest → 255 (pass), so the
        # logo's relative contrast drives the fail pattern regardless of source
        # image brightness.
        active_mask = np.array([
            [(r - CENTER) ** 2 + (c - CENTER) ** 2 <= WAFER_RADIUS ** 2
             for c in range(GRID_SIZE)]
            for r in range(GRID_SIZE)
        ])
        active_vals = img_arr[active_mask]
        p_min = float(active_vals.min())
        p_max = float(active_vals.max())
        if p_max > p_min:
            img_arr = np.clip(
                (img_arr - p_min) / (p_max - p_min) * 255.0, 0.0, 255.0
            )

    records = []

    for row in range(GRID_SIZE):
        for col in range(GRID_SIZE):

            # Skip dies outside the circular wafer boundary
            if (row - CENTER) ** 2 + (col - CENTER) ** 2 > WAFER_RADIUS ** 2:
                continue

            pixel       = float(img_arr[row, col])
            param_vals  = {}   # test_name → measured value

            if mode == 'binary':
                should_pass = pixel >= 128

                if should_pass:
                    for param, spec in PARAMETERS.items():
                        param_vals[param] = _sample_in_spec(rng, spec)
                    die_pass_fail = True

                else:
                    # Generate all parameters normally first
                    for param, spec in PARAMETERS.items():
                        param_vals[param] = round(float(rng.normal(spec['mean'], spec['std'])), 3)

                    # Force one randomly chosen parameter outside spec.
                    # A minimum margin of 2% of the spec range ensures the value
                    # remains outside spec after rounding to 3 decimal places.
                    bad_param  = str(rng.choice(list(PARAMETERS.keys())))
                    bad_spec   = PARAMETERS[bad_param]
                    bad_range  = bad_spec['usl'] - bad_spec['lsl']
                    margin     = max(0.005, 0.02 * bad_range)
                    if rng.random() > 0.5:
                        # Push above USL
                        param_vals[bad_param] = round(float(
                            rng.uniform(bad_spec['usl'] + margin,
                                        bad_spec['usl'] + 0.12 * bad_range)
                        ), 3)
                    else:
                        # Push below LSL
                        param_vals[bad_param] = round(float(
                            rng.uniform(bad_spec['lsl'] - 0.12 * bad_range,
                                        bad_spec['lsl'] - margin)
                        ), 3)
                    die_pass_fail = False

            else:  # heatmap mode
                spec = PARAMETERS[heatmap_param]
                # Map pixel to parameter value; add small noise for realism
                val  = _pixel_to_param(pixel, spec, fail_fraction)
                val += float(rng.normal(0, spec['std'] * 0.12))
                param_vals[heatmap_param] = round(val, 3)

                # All other parameters always within spec
                for param, pspec in PARAMETERS.items():
                    if param != heatmap_param:
                        param_vals[param] = _sample_in_spec(rng, pspec)

                die_pass_fail = (
                    spec['lsl'] <= param_vals[heatmap_param] <= spec['usl']
                )

            # Emit one row per test parameter (long / tidy format)
            for param, spec in PARAMETERS.items():
                records.append({
                    'lot_id':    lot_id,
                    'wafer_id':  wafer_id,
                    'die_row':   row,
                    'die_col':   col,
                    'test_name': param,
                    'value':     param_vals[param],
                    'lsl':       spec['lsl'],
                    'usl':       spec['usl'],
                })

            # Emit one summary row — test_name='pass_fail', value=1/0 (numeric),
            # no spec limits.  Lets the frontend treat pass/fail like any other
            # test without special-casing it.
            records.append({
                'lot_id':    lot_id,
                'wafer_id':  wafer_id,
                'die_row':   row,
                'die_col':   col,
                'test_name': 'pass_fail',
                'value':     1.0 if die_pass_fail else 0.0,
                'lsl':       float('nan'),
                'usl':       float('nan'),
            })

    return pd.DataFrame(records)


def generate_dataset(seed: int = 42, fail_fraction: float = 0.15) -> pd.DataFrame:
    """
    Generate the full 2-lot, 10-wafer dataset.

    Each wafer encodes a different image pattern in its die test results.
    Seeds are deterministic so the output is reproducible.
    """
    frames = []
    for i, (lot_id, wafer_id, pattern, mode, heatmap_param) in enumerate(LOT_WAFER_PATTERNS):
        frames.append(generate_wafer(
            lot_id, wafer_id, pattern, mode, heatmap_param,
            seed=seed + i * 7,
            fail_fraction=fail_fraction,
        ))
    return pd.concat(frames, ignore_index=True)


# ── Preview generation ────────────────────────────────────────────────────

def save_previews(df: pd.DataFrame, out_dir: str = None) -> None:
    """
    Save one wafermap preview PNG per wafer with two panels:
      Left  — pass/fail wafermap  (green=pass, red=fail)
      Right — parameter value heatmap for the wafer's heatmap_param,
              coloured from LSL (red) through nominal (yellow) to USL (green).
              Values outside spec appear at the colour extremes.

    df must be the full long-format dataset (all test_names).
    """
    import matplotlib.pyplot as plt
    import matplotlib.colors as mcolors

    if out_dir is None:
        out_dir = os.path.join(DATA_DIR, 'previews')
    os.makedirs(out_dir, exist_ok=True)

    theta   = np.linspace(0, 2 * np.pi, 300)
    wafer_x = CENTER + WAFER_RADIUS * np.cos(theta)
    wafer_y = CENTER + WAFER_RADIUS * np.sin(theta)

    for (lot_id, wafer_id), wafer_df in df.groupby(['lot_id', 'wafer_id']):

        # Look up pattern info
        pattern_name, mode, heatmap_param = next(
            (p, m, h) for l, w, p, m, h in LOT_WAFER_PATTERNS
            if l == lot_id and w == wafer_id
        )
        spec = PARAMETERS[heatmap_param]

        # Subsets for each panel
        pf_df    = wafer_df[wafer_df['test_name'] == 'pass_fail']
        param_df = wafer_df[wafer_df['test_name'] == heatmap_param]

        # Build 2D grids
        pf_grid  = np.full((GRID_SIZE, GRID_SIZE), np.nan)
        val_grid = np.full((GRID_SIZE, GRID_SIZE), np.nan)
        for _, row in pf_df.iterrows():
            r, c = int(row['die_row']), int(row['die_col'])
            pf_grid[r, c] = float(row['value'])
        for _, row in param_df.iterrows():
            r, c = int(row['die_row']), int(row['die_col'])
            val_grid[r, c] = float(row['value'])

        yield_pct = pf_df['value'].mean() * 100

        fig, axes = plt.subplots(1, 2, figsize=(11, 5))
        fig.suptitle(f'{lot_id}/{wafer_id} — {pattern_name}',
                     fontsize=11, fontweight='bold')

        # ── Panel 1: pass / fail ──────────────────────────────────────────
        ax = axes[0]
        pf_cmap = mcolors.LinearSegmentedColormap.from_list(
            'pf', ['#d62728', '#2ca02c'], N=2
        )
        ax.imshow(pf_grid, cmap=pf_cmap, vmin=0, vmax=1,
                  origin='upper', interpolation='nearest')
        ax.plot(wafer_x, wafer_y, 'k-', lw=1.5)
        ax.set_title(f'Pass / Fail  |  Yield {yield_pct:.1f}%',
                     fontsize=9, fontweight='bold')
        ax.set_xlabel('Die Column')
        ax.set_ylabel('Die Row')
        ax.set_aspect('equal')

        # ── Panel 2: parameter value heatmap ─────────────────────────────
        ax = axes[1]
        im = ax.imshow(val_grid, cmap='RdYlGn',
                       vmin=spec['lsl'], vmax=spec['usl'],
                       origin='upper', interpolation='nearest')
        plt.colorbar(
            im, ax=ax, shrink=0.8, extend='both',
            label=f'{heatmap_param}  (LSL={spec["lsl"]}  USL={spec["usl"]})',
        )
        ax.plot(wafer_x, wafer_y, 'k-', lw=1.5)
        ax.set_title(f'{heatmap_param} Heatmap', fontsize=9, fontweight='bold')
        ax.set_xlabel('Die Column')
        ax.set_ylabel('Die Row')
        ax.set_aspect('equal')

        fname = f'{lot_id}_{wafer_id}_{pattern_name}.png'
        plt.tight_layout()
        plt.savefig(os.path.join(out_dir, fname), dpi=120, bbox_inches='tight')
        plt.close()
        print(f'  Preview: {fname}  (yield {yield_pct:.1f}%)')


# ── Entry point ───────────────────────────────────────────────────────────

if __name__ == '__main__':
    print('Generating dataset...')
    df = generate_dataset()

    n_wafers = df.groupby(['lot_id', 'wafer_id']).ngroups
    n_dies   = df[['lot_id', 'wafer_id', 'die_row', 'die_col']].drop_duplicates().shape[0]

    csv_path = os.path.join(DATA_DIR, 'wafer_data.csv')
    df.to_csv(csv_path, index=False)
    print(f'Saved: {csv_path}  ({len(df):,} rows | {n_dies:,} unique dies across {n_wafers} wafers)')

    print('\nCSV columns:', list(df.columns))
    print('\nYield by wafer:')
    yield_summary = (
        df[df['test_name'] == 'pass_fail']
        .groupby(['lot_id', 'wafer_id'])['value']
        .mean().mul(100).round(1)
    )
    print(yield_summary.to_string())

    print('\nGenerating previews...')
    save_previews(df)

    print('\nDone. Open data/previews/ to review the wafermap patterns.')
