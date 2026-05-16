"""
generate_charts.py — Charts for the talk.

  hype       — How Gen AI's capability waves prevent the Gartner cycle from completing.
               Ghost Gartner curve (predicted) vs. actual AI trajectory (interrupted).
               Y = Expectations, X = Time. No "You are here."

  industry   — Industry 1.0 → 4.0 overview staircase. Each revolution has a complete
               Gartner hump; steps narrow toward the right (acceleration is visible).
               Industry 4.0 hump is incomplete. Dark labels, high contrast.

  industry4  — Blown-up Industry 4.0 detail. Same visual language as industry chart
               but zoomed into 2000–present. MES / SPC / BI / Gen AI sub-stages,
               each with its own Gartner hump. Gen AI hump is still rising.

  table      — Before/after automation table. Five rows of "what engineers used to
               do" → "what replaced it," with the last row left open on purpose.

  reasons    — 2x2 sketch grid of the four reasons to port a BI dashboard to a web
               app (Portability / Extensibility / Transparency / Future-proof).
               Paired visually with costs on the adjacent slide.

  costs      — 2x2 sketch grid of the four costs of porting (Hosting / Maintenance
               / Upfront time / Governance). Same layout as reasons; darker accent
               so the honest-trade-off framing reads at a glance.

  staircase  — Industry 4.0 staircase: Collect / Monitor / Analyze / Decide blocks
               with stickman characters on each built step. Same visual language
               as the other charts. Gen AI sits on Decide; the next step is "???".

  template-summary  — Eight-row reference table summarising prompt_template.md.
                      Used right after the prompt-template walkthrough.

  session-build     — Per-turn table of the build phase, from session_stats.csv.
  session-bugfix    — Per-turn table of the bug-fix phase, from
                      session_stats_bugfix.csv.
  session-polish    — Per-turn table of the polish phase, from
                      session_stats_polish.csv.

Outputs (prefixed gen_ so they are easy to identify and gitignore):
    assets/generated/gen_hype_cycle.png
    assets/generated/gen_industry_ramp.png
    assets/generated/gen_industry4_detail.png
    assets/generated/gen_automation_table.png
    assets/generated/gen_reasons_grid.png
    assets/generated/gen_costs_grid.png
    assets/generated/gen_industry_staircase.png
    assets/generated/gen_template_summary.png
    assets/generated/gen_session_build.png
    assets/generated/gen_session_bugfix.png
    assets/generated/gen_session_polish.png

Usage:
    python assets/generated/generate_charts.py --mode hype
    python assets/generated/generate_charts.py --mode template-summary
    python assets/generated/generate_charts.py --mode session-build
    python assets/generated/generate_charts.py --all
"""

import argparse
import os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

_HERE = os.path.dirname(os.path.abspath(__file__))

_OUTPUT = {
    'hype':             os.path.join(_HERE, 'gen_hype_cycle.png'),
    'industry':         os.path.join(_HERE, 'gen_industry_ramp.png'),
    'industry4':        os.path.join(_HERE, 'gen_industry4_detail.png'),
    'table':            os.path.join(_HERE, 'gen_automation_table.png'),
    'reasons':          os.path.join(_HERE, 'gen_reasons_grid.png'),
    'costs':            os.path.join(_HERE, 'gen_costs_grid.png'),
    'session-build':    os.path.join(_HERE, 'gen_session_build.png'),
    'session-bugfix':   os.path.join(_HERE, 'gen_session_bugfix.png'),
    'session-polish':   os.path.join(_HERE, 'gen_session_polish.png'),
    'staircase':        os.path.join(_HERE, 'gen_industry_staircase.png'),
    'template-summary': os.path.join(_HERE, 'gen_template_summary.png'),
    'qr-repo':          os.path.join(_HERE, 'gen_qr_repo.png'),
}

# Public GitHub repo URL — encoded into gen_qr_repo.png and referenced
# verbatim on the closing slides next to the QR. Update both at once.
_REPO_URL = 'https://github.com/openafox/csmantech-2026'

# Session-stats CSVs live under presentation/assets/, one level above this dir.
_ASSETS_DIR = os.path.dirname(_HERE)

# ── Colour palette ────────────────────────────────────────────────────────────
C_BLUE      = '#007AAA'
C_BLUE_DARK = '#005580'
C_GHOST     = '#CCCCCC'
C_LABEL     = '#333333'
C_AXIS      = '#666666'
C_SUBTITLE  = '#888888'


# ── Shared helper ─────────────────────────────────────────────────────────────

def _gartner_hump(x, x0, x1, y_floor, y_peak, complete=True):
    """
    Draw a Gartner-style hump over [x0, x1] on an arbitrary x axis.

    complete=True  → full cycle: trigger → peak → trough → slope → plateau
    complete=False → rising-only: trigger → peak, slowly falling (no trough/plateau)

    Returns y array (np.nan outside [x0, x1], floored at y_floor).
    """
    w   = x1 - x0
    amp = y_peak - y_floor

    pk = x0 + w * 0.28       # peak position
    tr = x0 + w * 0.55       # trough position
    sl = x0 + w * 0.74       # slope position
    pt = x0 + w * 0.87       # plateau onset

    plateau_h = y_floor + amp * 0.55

    if complete:
        y  = y_floor + amp       * np.exp(-((x - pk) ** 2) / (2 * (w * 0.08) ** 2))
        y -= amp * 0.33          * np.exp(-((x - tr) ** 2) / (2 * (w * 0.09) ** 2))
        y += amp * 0.30          * np.exp(-((x - sl) ** 2) / (2 * (w * 0.09) ** 2))
        y += (plateau_h - y_floor) / (1 + np.exp(-22 * (x - pt) / w))
    else:
        # Asymmetric Gaussian: steep rise, gentle fall, no trough
        y = y_floor + amp * np.where(
            x < pk,
            np.exp(-((x - pk) ** 2) / (2 * (w * 0.10) ** 2)),
            np.exp(-((x - pk) ** 2) / (2 * (w * 0.18) ** 2)),
        )

    y = np.where((x >= x0) & (x <= x1), y, np.nan)
    return np.fmax(y, y_floor)


# ─────────────────────────────────────────────────────────────────────────────
#  CHART 1 — Hype: The Hype Cycle Cannot Complete
# ─────────────────────────────────────────────────────────────────────────────

def build_hype(ax):
    """
    Two layers:
      Ghost (dashed gray) — the textbook hype arc Gen AI "should" have followed:
        ChatGPT triggers → peak early 2023 → trough mid-2023 → slope → plateau 2025.
      Actual (solid blue) — the real trajectory: each new capability wave fires before
        the previous cycle reaches its trough, so the plateau is never reached.
    The gap between the ghost plateau and the actual line is the story.
    """
    M_TOTAL = 41          # months: Nov 2022 (month 1) → Apr 2026 (month 41)
    def tm(m): return (m - 1) / M_TOTAL   # normalise to [0, 1]

    t = np.linspace(0, 1, 4000)

    # ── Ghost hype curve (textbook single-cycle prediction) ──────────────────
    # One full cycle originating from ChatGPT (month 1).
    # Peak at month 4, trough at month 18, slope month 28, plateau month 34+.
    PLATEAU_H = 0.48

    def ghost(x):
        peak    =  0.60 * np.exp(-((x - tm(4)  ) ** 2) / (2 * 0.030 ** 2))
        trough  = -0.30 * np.exp(-((x - tm(18) ) ** 2) / (2 * 0.060 ** 2))
        slope   =  0.34 * np.exp(-((x - tm(28) ) ** 2) / (2 * 0.060 ** 2))
        plateau =  PLATEAU_H * (1 / (1 + np.exp(-35 * (x - tm(34)))))
        return np.maximum(0.04 + peak + trough + slope + plateau, 0)

    yg = ghost(t)
    ax.plot(t, yg, color=C_GHOST, linewidth=1.8, linestyle='--', zorder=2)

    # Phase labels on ghost curve — descriptive names, not trademarked
    ghost_labels = [
        (tm(4),   0.72,  'Peak of\nExpectations',    'center'),
        (tm(18), -0.04,  'Valley of\nSkepticism',    'center'),
        (tm(28),  0.54,  'Path to\nAdoption',        'center'),
        (tm(37),  PLATEAU_H + 0.06, 'Plateau of\nMature Value', 'center'),
    ]
    for px, py, label, ha in ghost_labels:
        ax.text(px, py, label, ha=ha, va='bottom', fontsize=7,
                color=C_GHOST, style='italic', linespacing=1.25)

    # Plateau ceiling line
    ax.axhline(y=PLATEAU_H, color=C_GHOST, linewidth=1.0,
               linestyle=':', xmin=0, xmax=1, zorder=1)

    # ── Actual trajectory ─────────────────────────────────────────────────────
    # Each wave fires before the previous cycle reaches its trough.
    # Parameters: (trigger_month, peak_month, peak_height, rise_sigma, fall_sigma, label)
    # Tighter fall_sigma = faster descent toward trough; next trigger interrupts it.
    waves = [
        ( 1,  4, 0.52, 0.024, 0.070, 'ChatGPT\nNov 2022'),
        ( 5,  8, 0.70, 0.022, 0.078, 'GPT-4\nMar 2023'),
        (14, 17, 0.65, 0.020, 0.074, 'Multimodal /\nAssistants'),
        (20, 23, 0.84, 0.020, 0.082, 'GPT-4o /\nClaude 3.5'),
        (28, 31, 0.90, 0.020, 0.078, 'AI Agents'),
        (36, 39, 1.02, 0.018, 0.078, 'Reasoning\nModels'),
    ]

    ya = np.full_like(t, 0.04)
    for m_trig, m_peak, h, rs, fs, _ in waves:
        cx = tm(m_peak)
        ya += h * np.where(
            t < cx,
            np.exp(-((t - cx) ** 2) / (2 * rs ** 2)),
            np.exp(-((t - cx) ** 2) / (2 * fs ** 2)),
        )
    ya = np.clip(ya, 0, 1.55)

    ax.fill_between(t, 0, ya, alpha=0.10, color=C_BLUE, zorder=2)
    ax.plot(t, ya, color=C_BLUE, linewidth=2.6, zorder=4)

    # ── Peak dots and labels ──────────────────────────────────────────────────
    for m_trig, m_peak, h, rs, fs, label in waves:
        cx  = tm(m_peak)
        idx = np.argmin(np.abs(t - cx))
        py  = ya[idx]
        ax.plot(cx, py, 'o', color=C_BLUE_DARK, markersize=4.5, zorder=5)
        ax.text(cx, py + 0.035, label, ha='center', va='bottom',
                fontsize=7, color=C_LABEL, linespacing=1.2)

    # ── "Never reached" annotation ────────────────────────────────────────────
    # Show a vertical gap between plateau ceiling and today's actual level
    today_x  = tm(41)
    today_idx = np.argmin(np.abs(t - today_x))
    today_y  = ya[today_idx]
    gap_x    = 0.96
    ax.annotate('', xy=(gap_x, PLATEAU_H), xytext=(gap_x, today_y),
                arrowprops=dict(arrowstyle='<->', color=C_GHOST, lw=1.2))
    ax.text(gap_x + 0.015, (PLATEAU_H + today_y) / 2,
            'plateau\nnever\nreached',
            ha='left', va='center', fontsize=6.5,
            color=C_GHOST, style='italic', linespacing=1.2)

    # ── Axes ──────────────────────────────────────────────────────────────────
    xticks  = [tm(m) for m in (1, 13, 25, 37, 41)]
    xlabels = ['Nov\n2022', '2023', '2024', '2025', 'Today']
    ax.set_xticks(xticks)
    ax.set_xticklabels(xlabels, fontsize=8.5, color=C_AXIS)
    ax.set_yticks([])
    ax.set_xlim(-0.02, 1.04)
    ax.set_ylim(-0.20, 1.50)
    ax.set_ylabel('Expectations', fontsize=11, color=C_AXIS,
                  labelpad=8, fontweight='bold')
    ax.spines[['top', 'right']].set_visible(False)
    ax.spines[['bottom', 'left']].set_color(C_AXIS)
    ax.tick_params(axis='x', colors=C_AXIS, length=4)
    ax.set_title('The Hype Cycle Cannot Complete', fontsize=13,
                 fontweight='bold', pad=14, color=C_LABEL)
    ax.text(0.5, -0.13,
            'Each new capability wave fires before the previous cycle reaches its trough',
            ha='center', va='bottom', transform=ax.transAxes,
            fontsize=8, color=C_SUBTITLE, style='italic')


# ─────────────────────────────────────────────────────────────────────────────
#  CHART 2 — Industry 1.0 → 4.0 Ramp
# ─────────────────────────────────────────────────────────────────────────────

def build_industry(ax):
    """
    Staircase overview: Industry 1.0 → 4.0.
    Schematic x-axis (not to scale) so I4.0 has room for labels.
    Each revolution gets a complete Gartner hump; I4.0 hump is incomplete.
    Labels are dark and placed ABOVE the shapes — readable at any size.
    """
    t = np.linspace(0, 13, 6000)

    # (x0, x1, y_floor, y_peak, label, descriptor, years, duration, complete, fill_color)
    steps = [
        (0.2,  4.6,  0.0, 1.50, 'Industry 1.0', 'Steam &\nMechanization',
         '~1760 – 1870', '~110 yrs', True,  '#AABBCC'),
        (4.6,  8.2,  1.0, 2.50, 'Industry 2.0', 'Electricity &\nMass Production',
         '~1870 – 1960', '~90 yrs',  True,  '#88AABF'),
        (8.2,  9.8,  2.0, 3.50, 'Industry 3.0', 'Computing &\nAutomation',
         '~1960 – 2000', '~40 yrs',  True,  '#6699B3'),
        (9.8, 12.5,  3.0, 4.50, 'Industry 4.0', 'Cyber-Physical\nSystems & AI',
         '~2000 – now',  '~25 yrs\n(ongoing)', False, '#4488AA'),
    ]

    # ── Draw each revolution ──────────────────────────────────────────────────
    for x0, x1, yf, yp, label, descriptor, years, dur, complete, fcolor in steps:
        # Shaded floor band (the "floor" this revolution permanently raised to)
        ax.fill_between([x0, x1], yf, yf + 0.18,
                        color=fcolor, alpha=0.35, zorder=2)
        # Horizontal floor line
        ax.plot([x0, x1], [yf, yf], color=C_BLUE_DARK, linewidth=1.5, zorder=3)

        # Adoption hump
        yh = _gartner_hump(t, x0, x1, yf, yp, complete=complete)
        mask = ~np.isnan(yh)
        ax.fill_between(t[mask], yf, yh[mask], color=fcolor, alpha=0.28, zorder=2)
        ax.plot(t[mask], yh[mask],
                color=C_BLUE if not complete else C_BLUE_DARK,
                linewidth=2.0 if not complete else 1.5,
                zorder=4)

        # Revolution label above hump, descriptor below label (not overlapping)
        x_mid = (x0 + x1) / 2
        ax.text(x_mid, yp + 0.50, label,
                ha='center', va='bottom', fontsize=9,
                fontweight='bold', color=C_LABEL)
        ax.text(x_mid, yp + 0.06, descriptor,
                ha='center', va='bottom', fontsize=7,
                color=C_SUBTITLE, style='italic', linespacing=1.25)

        # Year span below the floor
        ax.text(x_mid, yf - 0.18, years,
                ha='center', va='top', fontsize=7.5, color=C_AXIS)
        ax.text(x_mid, yf - 0.36, dur,
                ha='center', va='top', fontsize=7, color=C_SUBTITLE,
                style='italic', linespacing=1.2)

    # ── Incomplete marker for I4.0 ────────────────────────────────────────────
    ax.text(12.5, 4.00, '...still\nrising',
            ha='left', va='center', fontsize=7.5,
            color=C_BLUE, style='italic', linespacing=1.2)

    # ── "Accelerating" annotation ─────────────────────────────────────────────
    ax.annotate('Revolutions arriving faster',
                xy=(9.5, -0.80), xytext=(1.0, -0.80),
                ha='left', va='center', fontsize=8, color=C_AXIS,
                style='italic',
                arrowprops=dict(arrowstyle='->', color=C_AXIS, lw=1.2))

    # ── Axes ──────────────────────────────────────────────────────────────────
    ax.set_xlim(0, 13.2)
    ax.set_ylim(-1.0, 5.4)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.spines[['top', 'right', 'bottom']].set_visible(False)
    ax.spines['left'].set_visible(True)
    ax.spines['left'].set_color(C_AXIS)
    ax.set_ylabel('Capability', fontsize=11, color=C_AXIS,
                  labelpad=8, fontweight='bold')
    ax.set_title('Automation Has Been the Job Since the Beginning',
                 fontsize=13, fontweight='bold', pad=14, color=C_LABEL)
    ax.text(0.5, -0.12,
            'Each revolution raised the floor — the engineers who adapted gained leverage',
            ha='center', va='bottom', transform=ax.transAxes,
            fontsize=8, color=C_SUBTITLE, style='italic')
    ax.text(0.99, -0.19, '* Dates approximate',
            ha='right', va='bottom', transform=ax.transAxes,
            fontsize=6.5, color=C_SUBTITLE, style='italic')


# ─────────────────────────────────────────────────────────────────────────────
#  CHART 3 — Industry 4.0 Detail (blown-up)
# ─────────────────────────────────────────────────────────────────────────────

def build_industry4(ax):
    """
    Zoomed view of Industry 4.0 (2000 – present).
    Four capability waves each get their own hump.
    Gen AI hump is still rising (complete=False).
    Labels are broad by design: Integrated Operations (ISA-95),
    Real-time Quality (ASQ/NIST), Self-service Analytics (Tableau/Power BI era).
    """
    t = np.linspace(1998, 2032, 6000)

    # (year_start, year_end, y_floor, y_peak, label, complete, color)
    # Labels are intentionally broad — backed by ISA-95 (integration),
    # ASQ/NIST (real-time quality), Tableau/Power BI/Spotfire (self-service analytics).
    stages = [
        (2000, 2012, 0.0, 1.40, 'Integrated\nOperations',    True,  '#AABBCC'),
        (2005, 2018, 1.0, 2.40, 'Real-time\nQuality',        True,  '#88AABF'),
        (2012, 2023, 2.0, 3.40, 'Self-service\nAnalytics',   True,  '#6699B3'),
        (2020, 2031, 3.0, 4.60, 'Gen AI',                    False, '#007AAA'),
    ]

    for yr0, yr1, yf, yp, label, complete, fcolor in stages:
        yh = _gartner_hump(t, yr0, yr1, yf, yp, complete=complete)
        mask = ~np.isnan(yh)

        # Shaded band under hump
        ax.fill_between(t[mask], yf, yh[mask], color=fcolor, alpha=0.30, zorder=2)
        ax.plot(t[mask], yh[mask],
                color=C_BLUE if not complete else C_BLUE_DARK,
                linewidth=2.2 if not complete else 1.6,
                zorder=4)

        # Horizontal floor line
        ax.plot([yr0, yr1], [yf, yf], color=C_BLUE_DARK, linewidth=1.2,
                linestyle='--', alpha=0.5, zorder=3)

        # Label above the hump
        x_mid = (yr0 + yr1) / 2
        ax.text(x_mid, yp + 0.10, label,
                ha='center', va='bottom', fontsize=9,
                fontweight='bold', color=C_LABEL, linespacing=1.3)

    # ── Gen AI "still rising" marker ──────────────────────────────────────────
    ax.text(2031.5, 4.10, '...still\nrising',
            ha='left', va='center', fontsize=7.5,
            color=C_BLUE, style='italic', linespacing=1.2)

    # ── x-axis decade ticks only (avoids precise date claims) ────────────────
    for yr in [2000, 2010, 2020, 2030]:
        ax.axvline(yr, color=C_GHOST, linewidth=0.8, linestyle=':', zorder=1)
        ax.text(yr, -0.55, str(yr), ha='center', va='top',
                fontsize=8.5, color=C_AXIS)

    # ── "Dates approximate" footnote ─────────────────────────────────────────
    ax.text(0.99, -0.13, '* Dates approximate — illustrative pattern',
            ha='right', va='bottom', transform=ax.transAxes,
            fontsize=6.5, color=C_SUBTITLE, style='italic')

    # ── Axes ──────────────────────────────────────────────────────────────────
    ax.set_xlim(1997, 2033)
    ax.set_ylim(-0.80, 5.20)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.spines[['top', 'right', 'bottom']].set_visible(False)
    ax.spines['left'].set_visible(True)
    ax.spines['left'].set_color(C_AXIS)
    ax.set_ylabel('Capability', fontsize=11, color=C_AXIS,
                  labelpad=8, fontweight='bold')
    ax.set_title('Industry 4.0: Each Wave Raised the Floor',
                 fontsize=13, fontweight='bold', pad=14, color=C_LABEL)
    ax.text(0.5, -0.10,
            'Each capability wave followed the same adoption arc — '
            'Gen AI has not settled yet',
            ha='center', va='bottom', transform=ax.transAxes,
            fontsize=8, color=C_SUBTITLE, style='italic')


# ─────────────────────────────────────────────────────────────────────────────
#  Entry point
# ─────────────────────────────────────────────────────────────────────────────

# ─────────────────────────────────────────────────────────────────────────────
#  CHART 4 — Automation Table: The Job Keeps Moving Up a Layer
# ─────────────────────────────────────────────────────────────────────────────

def build_automation_table(ax):
    """
    Before/After table — five rows showing what each tool automated.
    Rows 1–3: done (MES, SPC monitoring, BI). Row 4: partial (Minitab/JMP).
    Row 5: open — the "?" punchline, highlighted in blue.
    """
    rows = [
        # (before_text,                             after_text,              status)
        ('Logged data by hand',                     'MES / ERP',             'done'),
        ('Watched SPC charts manually',             'SPC monitoring software','done'),
        ('Rebuilt reports in Excel',                'Spotfire / Power BI',   'done'),
        ('Calculated stats by hand',                'Minitab / JMP',         'partial'),
        ('Interpreted results,\nwrote recommendations', '?',                 'open'),
    ]

    N       = len(rows)
    ROW_H   = 0.88
    Y_TOP   = 4.10   # centre of top row
    X_L     = 2.05   # "before" column centre
    X_ARR   = 4.75   # arrow centre
    X_R     = 7.15   # "after" column centre
    X_STAT  = 9.45   # status mark

    y_centers = [Y_TOP - i * ROW_H for i in range(N)]
    y_max = Y_TOP + ROW_H / 2
    y_min = y_centers[-1] - ROW_H / 2

    # ── Row bands & dividers ──────────────────────────────────────────────────
    for i, yc in enumerate(y_centers):
        if rows[i][2] == 'open':
            ax.fill_between([0.1, 9.9], yc - ROW_H/2, yc + ROW_H/2,
                            color='#EEF5FF', zorder=0)
        elif i % 2 == 0:
            ax.fill_between([0.1, 9.9], yc - ROW_H/2, yc + ROW_H/2,
                            color='#F7F7F7', zorder=0)

    for i in range(N + 1):
        y_line = y_max - i * ROW_H
        ax.plot([0.1, 9.9], [y_line, y_line],
                color=C_GHOST, linewidth=0.9, zorder=1)

    # ── Column headers ────────────────────────────────────────────────────────
    HDR_Y = y_max + 0.22
    ax.text(X_L, HDR_Y, 'What engineers used to do',
            ha='center', va='bottom', fontsize=9.5,
            fontweight='bold', color=C_LABEL)
    ax.text(X_R, HDR_Y, 'What replaced it',
            ha='center', va='bottom', fontsize=9.5,
            fontweight='bold', color=C_LABEL)

    # ── Rows ──────────────────────────────────────────────────────────────────
    for i, (before, after, status) in enumerate(rows):
        yc = y_centers[i]
        is_open = (status == 'open')

        # Before text
        ax.text(X_L, yc, before,
                ha='center', va='center',
                fontsize=10 if is_open else 9,
                color=C_LABEL if is_open else C_AXIS,
                style='normal' if is_open else 'italic',
                fontweight='bold' if is_open else 'normal',
                linespacing=1.3, zorder=2)

        # Arrow
        ax.annotate('',
                    xy=(X_ARR + 0.38, yc), xytext=(X_ARR - 0.38, yc),
                    arrowprops=dict(arrowstyle='->', color=C_AXIS, lw=1.4),
                    zorder=2)

        # After text + status mark
        if status == 'done':
            ax.text(X_R, yc, after,
                    ha='center', va='center', fontsize=9,
                    color=C_BLUE_DARK, zorder=2)
            # Hand-drawn green checkmark — the xkcd sketch font can't render
            # Unicode ✓ cleanly (falls back to a tofu box), so draw it as
            # two line segments.
            ax.plot(
                [X_STAT - 0.12, X_STAT - 0.03, X_STAT + 0.16],
                [yc - 0.02, yc - 0.13, yc + 0.13],
                color='#3aaa6a', linewidth=2.4,
                solid_capstyle='round', solid_joinstyle='round',
                zorder=2,
            )
        elif status == 'partial':
            ax.text(X_R, yc, after,
                    ha='center', va='center', fontsize=9,
                    color=C_BLUE, zorder=2)
            ax.text(X_STAT, yc, 'faster —\nnot automated',
                    ha='center', va='center', fontsize=7.5,
                    color=C_SUBTITLE, style='italic',
                    linespacing=1.2, zorder=2)
        else:  # open
            ax.text(X_R, yc, '?',
                    ha='center', va='center', fontsize=30,
                    color=C_BLUE, fontweight='bold', zorder=2)
            # Hand-drawn left arrow (xkcd font can't render Unicode ← cleanly)
            ax.annotate('',
                xy=(X_STAT - 0.55, yc), xytext=(X_STAT - 0.20, yc),
                arrowprops=dict(arrowstyle='->', color=C_BLUE, lw=1.8),
                zorder=2)
            ax.text(X_STAT + 0.05, yc, 'still\nyou',
                    ha='left', va='center', fontsize=8.5,
                    color=C_BLUE, style='italic',
                    fontweight='bold', linespacing=1.2, zorder=2)

    # ── Title & subtitle ──────────────────────────────────────────────────────
    ax.set_title('The Job Keeps Moving Up a Layer',
                 fontsize=13, fontweight='bold', pad=14, color=C_LABEL)
    ax.text(0.5, -0.07,
            'Skepticism. Adoption. That task stopped being the job. Every time.',
            ha='center', va='bottom', transform=ax.transAxes,
            fontsize=8, color=C_SUBTITLE, style='italic')

    # ── Axes ──────────────────────────────────────────────────────────────────
    ax.set_xlim(0, 10)
    ax.set_ylim(y_min - 0.15, y_max + 0.55)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.spines[['top', 'right', 'bottom', 'left']].set_visible(False)


# ─────────────────────────────────────────────────────────────────────────────
#  CHARTS 5 & 6 — Reasons / Costs sketch grids
# ─────────────────────────────────────────────────────────────────────────────

def _draw_grid(ax, items, accent, title, subtitle):
    """
    2x2 sketch grid of (heading, body) items. Used by reasons and costs so
    the two adjacent slides share visual vocabulary: same box geometry, same
    typography, different accent colour.

    Edit the items list in build_reasons_grid / build_costs_grid to change
    copy — the layout auto-adjusts.
    """
    from matplotlib.patches import Rectangle

    box_w, box_h = 4.5, 2.6
    gap_x, gap_y = 0.7, 0.5

    for idx, (heading, body) in enumerate(items):
        col = idx % 2
        row = idx // 2
        x0 = col * (box_w + gap_x)
        y0 = (1 - row) * (box_h + gap_y)

        ax.add_patch(Rectangle(
            (x0, y0), box_w, box_h,
            fill=False, edgecolor=accent, linewidth=2.0, zorder=2,
        ))
        ax.text(x0 + box_w / 2, y0 + box_h - 0.35, heading,
                ha='center', va='top', fontsize=13,
                color=accent, fontweight='bold', zorder=3)
        ax.text(x0 + box_w / 2, y0 + box_h - 1.05, body,
                ha='center', va='top', fontsize=10,
                color=C_LABEL, linespacing=1.4, zorder=3)

    ax.set_xlim(-0.3, 2 * box_w + gap_x + 0.3)
    ax.set_ylim(-0.4, 2 * box_h + gap_y + 0.3)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.spines[['top', 'right', 'bottom', 'left']].set_visible(False)

    ax.set_title(title, fontsize=15, fontweight='bold', pad=14, color=C_LABEL)
    ax.text(0.5, -0.06, subtitle,
            ha='center', va='bottom', transform=ax.transAxes,
            fontsize=9, color=C_SUBTITLE, style='italic')


def build_reasons_grid(ax):
    """
    2x2 sketch grid of the four reasons to port a BI dashboard. Visually
    paired with build_costs_grid so the audience can see pros and cons in
    the same visual language.
    """
    reasons = [
        ('PORTABILITY',
         "It's a URL.\nEmail it. Open it anywhere.\nNo client install, no license."),
        ('EXTENSIBILITY',
         "Connects to live data,\ntriggers downstream actions,\nintegrates with APIs."),
        ('TRANSPARENCY',
         "Plain Python.\nReadable, editable by hand\nor by Gen AI."),
        ('FUTURE-PROOF',
         "Can call an AI model.\nNext wave: swap\na function call."),
    ]
    _draw_grid(ax, reasons, accent=C_BLUE,
        title='Four Reasons to Port a Dashboard',
        subtitle='A web app gets better with each new model; a BI dashboard moves only when you push it, or the vendor does.')


def build_costs_grid(ax):
    """
    2x2 sketch grid of the four costs of porting. Same layout as
    build_reasons_grid; darker accent sets the honest-trade-off tone.
    """
    costs = [
        ('HOSTING',
         "A server has to run it.\nInternal IT, cloud,\nor a container platform."),
        ('MAINTENANCE',
         "Gen AI handles most fixes.\nSometimes you still need\na human with Git access."),
        ('UPFRONT TIME',
         "First port takes longer\nthan opening Spotfire.\nScaffolding is reusable."),
        ('GOVERNANCE',
         "Live data feeds and\nAI model calls need\na security review."),
    ]
    _draw_grid(ax, costs, accent=C_BLUE_DARK,
        title='Four Costs You Sign Up For',
        subtitle='Not free, but mostly one-time and cheaper than most people assume.')


def _load_session_csv(filename):
    """Load a session-stats CSV from presentation/assets/.

    Schema: Time (UTC), Duration (s), API Calls, Context Tokens,
    Output Tokens, Action — one row per turn, no TOTAL row. We synthesize
    the totals from the data so the table always reflects whatever the
    CSV actually contains.

    Returns (data_rows, total_row). Each row is a dict with keys:
    time, duration_s (float), api_calls (int), context_tokens (int),
    output_tokens (int), action (str). The synthesized total carries
    action == 'TOTAL' and the last row's time as a placeholder (unused
    by the renderer).
    """
    import csv
    path = os.path.join(_ASSETS_DIR, filename)
    data = []
    with open(path, 'r', encoding='utf-8', newline='') as f:
        for raw in csv.DictReader(f):
            row = {
                'time':           raw.get('Time (UTC)', '') or '',
                'duration_s':     float(raw['Duration (s)']) if raw.get('Duration (s)') else 0.0,
                'api_calls':      int(raw['API Calls']) if raw.get('API Calls') else 0,
                'context_tokens': int(raw['Context Tokens']) if raw.get('Context Tokens') else 0,
                'output_tokens': int(raw['Output Tokens']) if raw.get('Output Tokens') else 0,
                'action':         (raw.get('Action') or '').strip(),
            }
            # Skip a stray TOTAL row if a CSV ever ships with one again —
            # we recompute it ourselves to avoid double-counting.
            if row['action'].upper().startswith('TOTAL'):
                continue
            data.append(row)

    if not data:
        return [], None

    total = {
        'time':           data[-1]['time'],
        'duration_s':     sum(r['duration_s']     for r in data),
        'api_calls':      sum(r['api_calls']      for r in data),
        'context_tokens': sum(r['context_tokens'] for r in data),
        'output_tokens':  sum(r['output_tokens']  for r in data),
        'action':         'TOTAL',
    }
    return data, total


def _fmt_hms(total_seconds: float) -> str:
    """Format a non-negative duration in seconds as H:MM:SS — e.g.
    162.8 -> '0:02:43', 1855.2 -> '0:30:55', 9240 -> '2:34:00'. Used for
    BOTH Elapsed and Thinking columns so the two read as the same unit
    at a glance ("0:02:43" thinking next to "0:16:00" elapsed is
    unambiguous; the previous M:SS / H:MM mix was not)."""
    s = int(round(total_seconds))
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    return f'{h}:{m:02d}:{sec:02d}'


# ── Opus 4.7 pricing (per million tokens) ────────────────────────────────
_PRICE_IN_FRESH    = 15.00   # uncached input tokens
_PRICE_IN_CACHED   = 1.50    # 90% cache discount
_PRICE_OUT         = 75.00


def _cost_bounds(context_tokens: int, output_tokens: int) -> tuple[float, float]:
    """Return (low, high) USD cost bounds. Low assumes 100% cached input;
    high assumes 100% fresh input. Real sessions land in between, but the
    bounds frame the audience's "what could this cost?" question honestly."""
    out_cost = output_tokens * _PRICE_OUT / 1e6
    low      = context_tokens * _PRICE_IN_CACHED / 1e6 + out_cost
    high     = context_tokens * _PRICE_IN_FRESH  / 1e6 + out_cost
    return low, high


def _parse_time_hm(text: str) -> int:
    """Parse 'HH:MM' (UTC time-of-day) into minutes since midnight.
    Returns -1 if the text is empty / unparseable so callers can skip it."""
    if not text:
        return -1
    parts = text.strip().split(':')
    if len(parts) < 2:
        return -1
    try:
        return int(parts[0]) * 60 + int(parts[1])
    except ValueError:
        return -1


def _elapsed_minutes(rows):
    """Compute elapsed wall-clock minutes (since the first row's time-of-day)
    for every data row, plus the full-session span. Handles a single
    midnight rollover by adding 24h whenever the next row's HH:MM falls
    earlier than the previous one. Returns (per_row_elapsed, total_span)."""
    times = [_parse_time_hm(r['time']) for r in rows]
    if not times or times[0] < 0:
        return [0] * len(rows), 0
    base = times[0]
    rolled = []
    offset = 0
    prev = times[0]
    for t in times:
        if t < 0:
            rolled.append(prev + offset)
            continue
        if t + offset < prev:
            offset += 24 * 60
        prev = t + offset
        rolled.append(prev)
    return [t - base for t in rolled], (rolled[-1] - base) if rolled else 0


def _build_session_table(ax, csv_name, title, subtitle, note=None):
    """Render a session-stats table (Elapsed | Thinking | Context | Output |
    Action) with row bands and a highlighted totals row. Matches the visual
    language of build_automation_table so the table slides share vocabulary.

    'Elapsed' = wall-clock H:MM since the first turn (how far into the
    session each turn happened). 'Thinking' = active model time for that
    turn alone (Duration (s) from the CSV). 'Context' = tokens sent to the
    model (input + cache); 'Output' = tokens Claude generated.

    A computed cost-bounds line is auto-rendered below the subtitle using
    the totals from the CSV. Optional `note` renders a second italic line
    after the cost line (e.g., the rate breakdown).
    """
    data, total = _load_session_csv(csv_name)
    elapsed_per_row, span_minutes = _elapsed_minutes(data)
    rows = list(data) + ([total] if total else [])

    N       = len(rows)
    # Row height adapts to row count so 7-row and 18-row tables both fit
    # the slide cleanly without manual tuning per table.
    ROW_H   = max(0.30, min(0.55, 6.0 / max(N, 1)))
    Y_TOP   = 6.00
    # Five columns; widen the action column by tightening the leading
    # numeric columns so long action descriptions don't wrap awkwardly.
    X_ELA   = 0.65     # elapsed wall time (H:MM)
    X_THK   = 1.55     # per-turn thinking time
    X_CTX   = 2.85     # context tokens (right-aligned data, centered header)
    X_OUT   = 4.30     # output tokens
    X_ACT_L = 5.10     # action (left-aligned start)

    y_centers = [Y_TOP - i * ROW_H for i in range(N)]
    y_max = Y_TOP + ROW_H / 2
    y_min = y_centers[-1] - ROW_H / 2

    # Row bands + dividers
    for i, yc in enumerate(y_centers):
        is_total = rows[i] is total
        if is_total:
            ax.fill_between([0.1, 11.9], yc - ROW_H/2, yc + ROW_H/2,
                            color='#EEF5FF', zorder=0)
        elif i % 2 == 0:
            ax.fill_between([0.1, 11.9], yc - ROW_H/2, yc + ROW_H/2,
                            color='#F7F7F7', zorder=0)

    for i in range(N + 1):
        y_line = y_max - i * ROW_H
        ax.plot([0.1, 11.9], [y_line, y_line],
                color=C_GHOST, linewidth=0.9, zorder=1)

    # Column headers
    HDR_Y = y_max + 0.18
    FONT  = 9 if N > 12 else 10
    ax.text(X_ELA, HDR_Y, 'Elapsed',
            ha='center', va='bottom', fontsize=FONT,
            fontweight='bold', color=C_LABEL)
    ax.text(X_THK, HDR_Y, 'Thinking',
            ha='center', va='bottom', fontsize=FONT,
            fontweight='bold', color=C_LABEL)
    ax.text(X_CTX, HDR_Y, 'Context',
            ha='center', va='bottom', fontsize=FONT,
            fontweight='bold', color=C_LABEL)
    ax.text(X_OUT, HDR_Y, 'Output',
            ha='center', va='bottom', fontsize=FONT,
            fontweight='bold', color=C_LABEL)
    ax.text(X_ACT_L, HDR_Y, 'Action',
            ha='left', va='bottom', fontsize=FONT,
            fontweight='bold', color=C_LABEL)

    # Rows
    for i, row in enumerate(rows):
        yc = y_centers[i]
        is_total = row is total
        color = C_BLUE_DARK if is_total else C_LABEL
        weight = 'bold' if is_total else 'normal'
        # Totals show the full session span (last row time minus first);
        # per-turn rows show wall time elapsed since the first row.
        # Elapsed comes in minutes from _elapsed_minutes; multiply by 60
        # so both columns share the H:MM:SS formatter.
        if is_total:
            ela_text = _fmt_hms(span_minutes * 60.0)
            thk_text = _fmt_hms(row['duration_s'])
            # Replace the empty TOTAL action with the computed cost bounds
            # so the row carries the bottom-line dollar figure.
            low, high = _cost_bounds(row['context_tokens'],
                                     row['output_tokens'])
            action_text = f'Cost: ${low:.0f} to ${high:.0f}'
        else:
            ela_text = _fmt_hms(elapsed_per_row[i] * 60.0)
            thk_text = _fmt_hms(row['duration_s'])
            action_text = row['action']

        ax.text(X_ELA, yc, ela_text,
                ha='center', va='center', fontsize=FONT,
                color=color, fontweight=weight, zorder=2)

        ax.text(X_THK, yc, thk_text,
                ha='center', va='center', fontsize=FONT,
                color=color, fontweight=weight, zorder=2)

        ax.text(X_CTX, yc, f"{row['context_tokens']:,}",
                ha='center', va='center', fontsize=FONT,
                color=color, fontweight=weight, zorder=2)

        ax.text(X_OUT, yc, f"{row['output_tokens']:,}",
                ha='center', va='center', fontsize=FONT,
                color=color, fontweight=weight, zorder=2)

        ax.text(X_ACT_L, yc, action_text,
                ha='left', va='center', fontsize=FONT,
                color=color, fontweight=weight,
                style='italic' if is_total else 'normal',
                parse_math=False, zorder=2)

    # Title above; subtitle (if any) just below the title and above the table
    # so the audience reads context first, then the data, then the footers.
    ax.set_title(title, fontsize=14, fontweight='bold',
                 pad=30 if subtitle else 14, color=C_LABEL)
    if subtitle:
        ax.text(0.5, 1.02, subtitle,
                ha='center', va='bottom', transform=ax.transAxes,
                fontsize=9, color=C_SUBTITLE, style='italic')

    # Footer lines below the table:
    #   1) column legend (what Context / Output mean) — same on every table
    #   2) rate note (Opus 4.7 pricing) — same on every table
    # Cost figure itself lives in the Action column of the TOTAL row above.
    ax.text(0.5, -0.05, _COLUMN_LEGEND,
            ha='center', va='bottom', transform=ax.transAxes,
            fontsize=9, color=C_SUBTITLE, style='italic',
            parse_math=False)
    if note:
        ax.text(0.5, -0.11, note,
                ha='center', va='bottom', transform=ax.transAxes,
                fontsize=8, color=C_SUBTITLE, style='italic',
                parse_math=False)

    ax.set_xlim(0, 12)
    ax.set_ylim(y_min - 0.30, y_max + 0.55)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.spines[['top', 'right', 'bottom', 'left']].set_visible(False)


_COLUMN_LEGEND = ('Context = tokens sent to model; '
                  'Output = tokens Claude generated.')

_COST_NOTE = ('Opus 4.7 rates: $15 / $75 per MTok in / out, '
              'cached input at $1.50 per MTok.')


def build_session_build_table(ax):
    # Reads the audience-facing summary CSV. The full per-turn raw data
    # lives next to it in session_stats.csv (preserved for archival).
    _build_session_table(ax, 'session_stats_summary.csv',
        title='Build phase: design, plan, files, running app',
        subtitle='Compressed from 16 actual turns; most of the wall clock is human review.',
        note=_COST_NOTE)


def build_session_bugfix_table(ax):
    _build_session_table(ax, 'session_stats_bugfix_summary.csv',
        title='Bug-fix phase: cross-chart selection',
        subtitle='Compressed from 17 actual turns; real debugging took longer than the build.',
        note=_COST_NOTE)


def build_session_polish_table(ax):
    _build_session_table(ax, 'session_stats_polish_summary.csv',
        title='Polish phase: jitter, fonts, layout',
        subtitle='Short prompts in, working refinements out.',
        note=_COST_NOTE)


# ─────────────────────────────────────────────────────────────────────────────
#  CHART — Prompt Template Summary (8 sections)
# ─────────────────────────────────────────────────────────────────────────────

def build_template_summary_table(ax):
    """Three-column reference table summarising the eight sections of
    prompt_template.md. Used right after the prompt-template walkthrough so
    the audience has an at-a-glance map of the whole template before the
    demo proceeds. Edit the rows in-place to keep the slide in sync with
    the template if its structure changes.
    """
    rows = [
        ('1. Review Before Building',
         'Clarifying questions, then a 2-part plan (Design, Plan)',
         'Catches wrong assumptions before any code'),
        ('2. Standing Instructions',
         'Code quality rules, module structure, dependency handling',
         'One file at a time, with reviewable comments'),
        ('3. Dashboard Overview',
         'Source tool, purpose, layout + screenshots',
         'Visual ground truth Claude can see'),
        ('4. Data Source',
         'Connection, schema, dataset size',
         'Defines what the app reads from'),
        ('5. Chart Inventory',
         'Every component: type, axes, encoding',
         'Prevents Claude inventing visuals'),
        ('6. Interactivity',
         'Selection granularity, cross-chart linking, clear gestures',
         'Most-underspecified section, biggest-impact'),
        ('7. Business Logic',
         'Formulas, thresholds, edge cases',
         'Where wrong guesses hurt the most'),
        ('8. Output Requirements',
         'App directory, delivery order, run-and-verify',
         'Closes the loop — Claude proves it works'),
    ]

    N      = len(rows)
    ROW_H  = 0.78
    Y_TOP  = 5.40
    X_SEC  = 0.55     # left edge of "Section" column (left-aligned text)
    X_WHAT = 4.20     # left edge of "What it asks for"
    X_WHY  = 8.30     # left edge of "Why it matters"
    X_END  = 11.90

    y_centers = [Y_TOP - i * ROW_H for i in range(N)]
    y_max = Y_TOP + ROW_H / 2
    y_min = y_centers[-1] - ROW_H / 2

    # Row bands & dividers
    for i, yc in enumerate(y_centers):
        if i % 2 == 0:
            ax.fill_between([0.20, X_END], yc - ROW_H/2, yc + ROW_H/2,
                            color='#F7F7F7', zorder=0)
    for i in range(N + 1):
        y_line = y_max - i * ROW_H
        ax.plot([0.20, X_END], [y_line, y_line],
                color=C_GHOST, linewidth=0.9, zorder=1)

    # Column headers
    HDR_Y = y_max + 0.20
    ax.text(X_SEC,  HDR_Y, 'Section',         ha='left', va='bottom',
            fontsize=11, fontweight='bold', color=C_LABEL)
    ax.text(X_WHAT, HDR_Y, 'What it asks for', ha='left', va='bottom',
            fontsize=11, fontweight='bold', color=C_LABEL)
    ax.text(X_WHY,  HDR_Y, 'Why it matters',  ha='left', va='bottom',
            fontsize=11, fontweight='bold', color=C_LABEL)

    # Rows
    for i, (sec, what, why) in enumerate(rows):
        yc = y_centers[i]
        ax.text(X_SEC, yc, sec,
                ha='left', va='center', fontsize=10.5,
                color=C_BLUE_DARK, fontweight='bold', zorder=2)
        ax.text(X_WHAT, yc, what,
                ha='left', va='center', fontsize=10,
                color=C_LABEL, zorder=2)
        ax.text(X_WHY, yc, why,
                ha='left', va='center', fontsize=10,
                color=C_AXIS, style='italic', zorder=2)

    ax.set_title('Prompt Template at a Glance: Eight Sections',
                 fontsize=14, fontweight='bold', pad=14, color=C_LABEL)
    ax.text(0.5, -0.04,
            'Fill in the brackets, attach screenshots, send. The structure does the rest.',
            ha='center', va='bottom', transform=ax.transAxes,
            fontsize=9, color=C_SUBTITLE, style='italic')

    ax.set_xlim(0, 12)
    ax.set_ylim(y_min - 0.25, y_max + 0.65)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.spines[['top', 'right', 'bottom', 'left']].set_visible(False)


# ─────────────────────────────────────────────────────────────────────────────
#  CHART 7 — Industry 4.0 Staircase
# ─────────────────────────────────────────────────────────────────────────────

_CHAR_DIR = os.path.join(os.path.dirname(_HERE), 'screenshots')


def _place_character(ax, img_name, x, y, zoom=0.10, anchor=(0.5, 0.0)):
    """Insert a PNG character at data coordinate (x, y), preserving pixel
    aspect ratio. anchor=(hx, vy) specifies which point of the image lands
    at (x, y): (0.5, 0) bottom-center, (0.5, 1) top-center, (1, 1) top-right.
    zoom scales the rendered image (relative to source pixel size).
    Silently skips if the file is missing so the chart still builds.
    """
    import matplotlib.image as mpimg
    from matplotlib.offsetbox import OffsetImage, AnnotationBbox
    path = os.path.join(_CHAR_DIR, img_name)
    if not os.path.exists(path):
        return
    img = mpimg.imread(path)
    imbox = OffsetImage(img, zoom=zoom)
    ab = AnnotationBbox(imbox, (x, y),
                        frameon=False,
                        box_alignment=anchor,
                        pad=0, zorder=7)
    ax.add_artist(ab)


def build_industry_staircase(ax):
    """Four ascending hand-drawn blocks plus a ghost fifth, with a speaker
    character (stickman_yay.png) on each built step and a "hanging on" version
    (stickman_hangon.png) gripping the top-left corner of the Decide block.
    Same xkcd sketch vocabulary as the other charts so the slide visually
    belongs.

    ── Tweak the character placement here ─────────────────────────────────
    Edit the four values below and re-run:
        python generate_charts.py --mode staircase
    then open gen_industry_staircase.png to preview.

    STAND_ZOOM     — size of yay characters (0.04-0.10). Bigger = taller.
    HANG_ZOOM      — size of hangon character (same scale). Keep ~25% larger
                     than STAND_ZOOM so he reads as the same person close up.
    HANG_X_OFFSET  — horizontal nudge from Decide's left edge, in data units.
                     Positive = further INTO Decide; negative = further OUT.
                     Try values in [-0.3, +0.3].
    HANG_Y_OFFSET  — vertical nudge from Decide's top edge, in data units.
                     Positive = hands above block; negative = hands below
                     block top (character lower / deeper inside block).
                     Try values in [-0.4, +0.2].
    """
    STAND_ZOOM    = 0.06
    HANG_ZOOM     = 0.075
    HANG_X_OFFSET = 0.4
    HANG_Y_OFFSET = 0.15

    from matplotlib.patches import Rectangle, FancyArrowPatch

    steps = [
        ('Collect',  'MES',            True,  1.8),
        ('Monitor',  'SPC',            True,  2.8),
        ('Analyze',  'BI',             True,  3.8),
        ('Decide',   'Gen AI',         False, 4.8),
    ]

    box_w = 1.9
    gap   = 0.35
    base  = 0.20
    x0    = 0.30
    C_BLUE_LIGHT = '#BDE3F2'

    for i, (verb, tool, built, h) in enumerate(steps):
        x = x0 + i * (box_w + gap)
        face = '#D9DCE2' if built else C_BLUE_LIGHT
        edge = '#9EA4B0' if built else C_BLUE_DARK

        ax.add_patch(Rectangle(
            (x, base), box_w, h,
            facecolor=face, edgecolor=edge,
            linewidth=2.8 if not built else 2.2, zorder=2,
        ))
        # Verb centered low in the block — leaves room for the stick figure
        # at the top so they don't visually collide.
        ax.text(x + box_w / 2, base + h * 0.35, verb,
                ha='center', va='center', fontsize=15,
                color=C_BLUE_DARK if not built else C_LABEL,
                fontweight='bold', zorder=3)
        # Tool name below each block
        ax.text(x + box_w / 2, base - 0.18, tool,
                ha='center', va='top', fontsize=10,
                color=C_BLUE_DARK if not built else C_AXIS,
                fontweight='bold' if not built else 'normal', zorder=3)

        # Character: stickman_yay.png standing on each built block, feet
        # on the block top. bottom-center anchor keeps the figure upright.
        cx = x + box_w / 2
        if built:
            _place_character(
                ax, 'stickman_yay.png',
                x=cx, y=base + h - 0.02,
                zoom=STAND_ZOOM, anchor=(0.5, 0.0),
            )

    # Hanging character: hands grip the top-left corner of Decide, body
    # dangles to the left over the gap above Analyze. Top-right anchor
    # puts the image's upper-right corner at the block's top-left.
    decide_x   = x0 + 3 * (box_w + gap)
    decide_top = base + steps[3][3]
    _place_character(
        ax, 'stickman_hangon.png',
        x=decide_x + HANG_X_OFFSET,
        y=decide_top + HANG_Y_OFFSET,
        zoom=HANG_ZOOM, anchor=(1.0, 1.0),
    )

    # Ghost 5th block — dashed outline, labeled "???".
    # Reinforces "the ramp isn't finishing"; Gen AI is not the last step.
    ghost_x = x0 + 4 * (box_w + gap)
    ghost_h = 5.6
    ax.add_patch(Rectangle(
        (ghost_x, base), box_w, ghost_h,
        facecolor='none', edgecolor='#B0B4BC',
        linewidth=2.0, linestyle='--', zorder=1,
    ))
    ax.text(ghost_x + box_w / 2, base + ghost_h - 0.5, '???',
            ha='center', va='top', fontsize=22,
            color='#8A8F99', fontweight='bold', zorder=3)
    ax.text(ghost_x + box_w / 2, base - 0.18, 'next wave',
            ha='center', va='top', fontsize=10,
            color='#8A8F99', style='italic', zorder=3)

    # Ramp arrow underneath
    y_ramp = base - 0.70
    ax.add_patch(FancyArrowPatch(
        (x0, y_ramp),
        (ghost_x + box_w, y_ramp),
        arrowstyle='->', mutation_scale=22,
        color=C_AXIS, linewidth=1.6, zorder=1,
    ))
    ax.text(x0, y_ramp - 0.22, 'Capability',
            ha='left', va='top', fontsize=9,
            color=C_SUBTITLE, style='italic')

    ax.set_title('Industry 4.0 never stopped. It just got a new accelerator.',
                 fontsize=14, fontweight='bold', pad=14, color=C_LABEL)
    ax.text(0.5, -0.08,
            'Each wave raised the capability floor. Gen AI is the next step, not a different ramp.',
            ha='center', va='bottom', transform=ax.transAxes,
            fontsize=9, color=C_SUBTITLE, style='italic')

    ax.set_xlim(x0 - 0.2, ghost_x + box_w + 0.2)
    ax.set_ylim(y_ramp - 0.60, base + ghost_h + 0.80)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.spines[['top', 'right', 'bottom', 'left']].set_visible(False)


_BUILDERS = {
    'hype':             build_hype,
    'industry':         build_industry,
    'industry4':        build_industry4,
    'table':            build_automation_table,
    'reasons':          build_reasons_grid,
    'costs':            build_costs_grid,
    'session-build':    build_session_build_table,
    'session-bugfix':   build_session_bugfix_table,
    'session-polish':   build_session_polish_table,
    'staircase':        build_industry_staircase,
    'template-summary': build_template_summary_table,
}


def _render_qr_repo() -> None:
    """Generate the GitHub-repo QR. Bypasses matplotlib — qrcode emits a
    PIL image directly. High error correction so the slide can crop /
    overlay logos later without breaking the scan."""
    import qrcode
    from qrcode.constants import ERROR_CORRECT_H
    qr = qrcode.QRCode(
        version=None,
        error_correction=ERROR_CORRECT_H,
        box_size=20,
        border=2,
    )
    qr.add_data(_REPO_URL)
    qr.make(fit=True)
    img = qr.make_image(fill_color='black', back_color='white')
    out = _OUTPUT['qr-repo']
    img.save(out)
    print(f'Saved: {out}  ({_REPO_URL})')


def render(mode: str) -> None:
    if mode == 'qr-repo':
        _render_qr_repo()
        return
    with plt.xkcd(scale=0.55, length=120, randomness=2):
        fig, ax = plt.subplots(figsize=(12, 5.5))
        fig.patch.set_facecolor('white')
        ax.set_facecolor('white')
        _BUILDERS[mode](ax)
        fig.tight_layout(pad=1.8)
        out = _OUTPUT[mode]
        fig.savefig(out, dpi=150, bbox_inches='tight',
                    facecolor='white', edgecolor='none')
        plt.close(fig)
    print(f'Saved: {out}')


if __name__ == '__main__':
    # qr-repo isn't in _BUILDERS (it bypasses matplotlib) — list the
    # combined choices explicitly so the CLI accepts it.
    _MODES = list(_BUILDERS.keys()) + ['qr-repo']
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=_MODES, default='hype')
    parser.add_argument('--all', action='store_true', help='Render all modes')
    args = parser.parse_args()
    modes = _MODES if args.all else [args.mode]
    for m in modes:
        render(m)
