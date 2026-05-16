"""
build_slides.py — Generate the CS MANTECH 2026 talk deck from the Qorvo template.

Run:
    python build_slides.py

Outputs:
    slides/cs-mantech-2026.pptx          — embedded MP4s; advance click plays
    slides/cs-mantech-2026-flat.pptx     — still-image-only fallback for
                                            rooms where MP4 playback may fail

Slide map:
  0    Title
  ---- [NO SLIDE] Audience poll — Gen AI usage + joke ----
  1    Hook Q1 — "AI is taking your job" + headline screenshots
  2    Hook Q2 — "This is slop" + headline screenshots
  3    Gartner: not apocalypse, chaos (thesis pivot)
  4    xkcd 1319 — Automation
  5    The Job Keeps Moving Up a Layer (gen_automation_table.png)
  6    Industry 4.0 progression — Collect / Monitor / Analyze / Decide
  7    xkcd #974 "The General Problem" (Bridge opener)
  8    Four reasons to port a dashboard (sketch — gen_reasons_grid.png)
  9    Four costs you sign up for (sketch — gen_costs_grid.png)
  10   "Curse of the live coding demo" meme — Princess Bride still (Demo opener)

  ---- DEMO BLOCK — one slide per step (videos in videos/, stills in images/demo/)
  11   Step 0a — Source Spotfire dashboard            (0_spotfire.mp4)
  12   Step 0b — Prompt template summary table        (gen_template_summary.png)
  13   Step 0c — Walk through prompt template         (0_prompt_template.mp4)
  14   Step 1  — Running the prompt                   (1_prompt.mp4)
  15   Step 2  — What Claude Asked (still)            (2_questions.png)
  16   Step 2b — Clarifying questions (video)         (2_response.mp4)
  17   Step 2c — Design Q&A (stacked images)          (3_design_questions.png + 3_design_response.png)
  18   Step 2d — Design decision: selection key       (3_design_agent_response.png)
  19   Step 3  — Part A Design                        (3_design.mp4)
  20   Step 4  — Part B Plan                          (4_plan.mp4)
  21   Step 5  — Files                                (5_files.mp4)
  22   Step 6  — Data smoke test                      (6_data_smoke_test.mp4)
  23   Step 7  — Run the app                          (7_run.mp4)
  24   Build stats table                              (gen_session_build.png)
  25   Step 8  — Initial Dash demo                    (8_dash_demo.mp4)
  26   Step 9a — Debug start                          (9_debug.png)
  27   Step 9b — Debug iteration                      (9_debug2.png)
  28   Step 9c — Debug result, after 17 turns         (9_debug_result.png)
  29   Bug-fix stats table                            (gen_session_bugfix.png)
  30   Step 10 — Final selection demo                 (10_select_demo.mp4)
  31   Polish stats table                             (gen_session_polish.png)
  32   Density jitter polish                          (box_pre.png / box_post.png)

  ---- CLOSING ----
  33   Honest Take (working with it / making it better)
  34   Take This Home — full repo (template + example + code + slides)
  35   Answer the title question (callback — all_wafers_and_tests.png)
  36   Closing (template's native Closing layout)
  ---- APPENDIX (not presented live) ----
  37   References & Credits (headlines + tools, incl. ScreenToGif)
  38   It's Not One Skill — It's Five (and a CLAUDE.md) (backup for Q&A)

Asset layout (under presentation/assets/):
  pptx_template.pptx
  videos/        MP4 demo recordings (one per step)
  images/demo/   Demo stills (poster + flat-pptx fallbacks)
  images/news/   Headline screenshots (Jobs_*, Slop_*)
  images/memes/  xkcd_1319, xkcd_974, curse_of_the_live_demo
  generated/     Charts emitted by generate_charts.py (gen_*.png)
  session_stats*.csv   Per-turn data for the three stats tables
"""

import os
import sys
try:
    from PIL import Image as _PILImage
    _PIL_AVAILABLE = True
except ImportError:
    _PIL_AVAILABLE = False
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.oxml.ns import qn
from pptx.enum.text import PP_ALIGN

_HERE        = os.path.dirname(os.path.abspath(__file__))
_ROOT        = os.path.dirname(_HERE)
_PROJECT     = os.path.dirname(_ROOT)
def _resolve_template():
    candidates = [
        os.path.join(_ROOT, 'assets', 'pptx_template.pptx'),
        os.path.join(_ROOT, 'assets', 'pptx_template.pptx'),
    ]
    for c in candidates:
        if os.path.exists(c):
            print(f'Using template: {c}')
            return c
    print('No template file found -- using python-pptx default')
    return None
TEMPLATE     = _resolve_template()
OUTPUT       = os.path.join(_HERE, 'cs-mantech-2026.pptx')
OUTPUT_FLAT  = os.path.join(_HERE, 'cs-mantech-2026-flat.pptx')
ASSETS       = os.path.join(_ROOT, 'assets')
VIDEOS       = os.path.join(ASSETS, 'videos')
DEMO_IMG     = os.path.join(ASSETS, 'images', 'demo')
NEWS_IMG     = os.path.join(ASSETS, 'images', 'news')
MEME_IMG     = os.path.join(ASSETS, 'images', 'memes')
GENERATED    = os.path.join(ASSETS, 'generated')
EXAMPLE_SS   = os.path.join(_PROJECT, 'example', 'screenshots')

# Module-level flag flipped by build() when producing the flat (still-image)
# variant. add_mp4_or_placeholder() consults it and falls back to the matching
# demo PNG (or extracted frame 0) instead of embedding the video shape.
_FLAT_MODE = False

# ── Qorvo brand colours ───────────────────────────────────────────────────
BLUE       = RGBColor(0, 161, 223)
DARK_BLUE  = RGBColor(0, 118, 169)
BLACK      = RGBColor(0, 0, 0)
WHITE      = RGBColor(255, 255, 255)
GRAY_MID   = RGBColor(119, 129, 151)


# ── Helpers ───────────────────────────────────────────────────────────────

def clear_slides(prs: Presentation) -> None:
    """Remove all demo slides from the template, keeping masters and layouts."""
    sldIdLst = prs.slides._sldIdLst
    for sId in list(sldIdLst):
        prs.part.drop_rel(sId.get(qn('r:id')))
        sldIdLst.remove(sId)


def add_slide(prs: Presentation, layout_name: str):
    layout = next(l for l in prs.slide_layouts if l.name == layout_name)
    return prs.slides.add_slide(layout)


def ph(slide, idx: int):
    """Return placeholder by idx; None if not found."""
    for p in slide.placeholders:
        if p.placeholder_format.idx == idx:
            return p
    return None


def set_title(slide, text: str) -> None:
    p = ph(slide, 0)
    if p:
        p.text = text


def set_subtitle(slide, text: str) -> None:
    """Set idx=13 subtitle placeholder."""
    p = ph(slide, 13)
    if p:
        p.text = text


def set_body(slide, bullets: list[str], idx: int = 1) -> None:
    """
    Replace body placeholder content with bullet lines.
    bullets: list of strings (or (text, level) tuples for indented bullets).
    """
    p = ph(slide, idx)
    if not p:
        return
    tf = p.text_frame
    tf.clear()
    for i, item in enumerate(bullets):
        if isinstance(item, tuple):
            text, level = item
        else:
            text, level = item, 0
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.text  = text
        para.level = level


GRAY_LIGHT = RGBColor(220, 222, 226)


def add_text_box(slide, text: str, left: float, top: float,
                 width: float, height: float,
                 font_size: int = 28, bold: bool = False,
                 color: RGBColor = BLACK, align=PP_ALIGN.LEFT) -> None:
    """Add a positioned text box (dimensions in inches)."""
    txBox = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    tf = txBox.text_frame
    tf.word_wrap = True
    para = tf.paragraphs[0]
    para.alignment = align
    run = para.add_run()
    run.text = text
    run.font.size  = Pt(font_size)
    run.font.bold  = bold
    run.font.color.rgb = color


def add_image_placeholder(slide, label: str, left: float, top: float,
                          width: float, height: float) -> None:
    """
    Add a gray rectangle placeholder for a screenshot image.
    Replace the shape in PowerPoint with an actual screenshot (Insert → Picture).
    label describes what screenshot belongs here.
    """
    shape = slide.shapes.add_shape(
        1,   # MSO_AUTO_SHAPE_TYPE.RECTANGLE
        Inches(left), Inches(top), Inches(width), Inches(height),
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = GRAY_LIGHT
    shape.line.color.rgb      = GRAY_MID

    tf = shape.text_frame
    tf.word_wrap = True
    para = tf.paragraphs[0]
    para.alignment = PP_ALIGN.CENTER
    run = para.add_run()
    run.text = label
    run.font.size  = Pt(10)
    run.font.color.rgb = GRAY_MID


def _insert_image_fit(slide, img_path: str,
                      left: float, top: float,
                      width: float, height: float) -> None:
    """
    Low-level: insert image at img_path preserving aspect ratio, centered in
    the bounding box. img_path must exist — callers check before calling.
    Requires PIL for aspect ratio calculation; falls back to stretching if
    PIL is unavailable.
    """
    if _PIL_AVAILABLE:
        with _PILImage.open(img_path) as img:
            iw, ih = img.size
        scale = min(width / iw, height / ih)
        fw, fh = iw * scale, ih * scale
        ox = (width - fw) / 2
        oy = (height - fh) / 2
        slide.shapes.add_picture(img_path,
            Inches(left + ox), Inches(top + oy),
            Inches(fw), Inches(fh))
    else:
        slide.shapes.add_picture(img_path,
            Inches(left), Inches(top), Inches(width), Inches(height))


def add_image_or_placeholder(slide, filename: str, label: str,
                             left: float, top: float,
                             width: float, height: float,
                             base_dir: str = None) -> None:
    """
    Insert image from <base_dir>/<filename> preserving aspect ratio. If
    base_dir is omitted, looks under each of the standard image dirs in
    turn (demo / news / memes / generated / videos). Falls back to a gray
    labeled placeholder so the deck always builds cleanly.
    """
    if base_dir is not None:
        candidates = [os.path.join(base_dir, filename)]
    else:
        candidates = [os.path.join(d, filename) for d in
                      (DEMO_IMG, NEWS_IMG, MEME_IMG, GENERATED, VIDEOS)]
    for path in candidates:
        if os.path.exists(path):
            _insert_image_fit(slide, path, left, top, width, height)
            return
    add_image_placeholder(slide, label, left, top, width, height)


def add_image_from(base_dir: str, slide, filename: str, label: str,
                   left: float, top: float,
                   width: float, height: float) -> None:
    """
    Insert image from base_dir/<filename> preserving aspect ratio.
    Falls back to a gray labeled placeholder. Used for images outside
    the standard assets/screenshots/ directory (e.g. example/screenshots/).
    """
    img_path = os.path.join(base_dir, filename)
    if os.path.exists(img_path):
        _insert_image_fit(slide, img_path, left, top, width, height)
    else:
        add_image_placeholder(slide, label, left, top, width, height)


def add_gif_or_placeholder(slide, filename: str, label: str,
                           left: float, top: float,
                           width: float, height: float) -> None:
    """
    Insert a pre-existing GIF from assets/videos/<filename> (no MP4 conversion).
    Falls back to a labeled placeholder if missing.
    """
    gif_path = os.path.join(VIDEOS, filename)
    if os.path.exists(gif_path):
        _insert_image_fit(slide, gif_path, left, top, width, height)
    else:
        add_image_placeholder(slide, label, left, top, width, height)


def _bind_video_to_advance_click(slide, video_shape) -> None:
    """
    Rewrite the slide's <p:timing> tree so that the slide-advance click
    triggers the video to play, rather than requiring a click on the video
    object itself. The next advance click after the video starts moves on
    to the next slide (the standard "Trigger Animation" pattern).

    python-pptx's add_movie() emits a <p:video> media node with an
    indefinite-delay condition that PowerPoint interprets as "click the
    video shape to play". Replacing it with a <p:seq nodeType=mainSeq>
    wrapping a playFrom(0.0) media-call binds the play action to the
    slide's main click sequence instead.
    """
    from lxml import etree
    spid = video_shape.shape_id
    nsmap = {
        'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
    }
    timing_xml = f'''
<p:timing xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:tnLst>
    <p:par>
      <p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot">
        <p:childTnLst>
          <p:seq concurrent="1" nextAc="seek">
            <p:cTn id="2" dur="indefinite" nodeType="mainSeq">
              <p:childTnLst>
                <p:par>
                  <p:cTn id="3" fill="hold">
                    <p:stCondLst><p:cond delay="indefinite"/></p:stCondLst>
                    <p:childTnLst>
                      <p:par>
                        <p:cTn id="4" fill="hold">
                          <p:stCondLst><p:cond delay="0"/></p:stCondLst>
                          <p:childTnLst>
                            <p:par>
                              <p:cTn id="5" presetID="1" presetClass="mediacall" presetSubtype="0" fill="hold" nodeType="afterEffect">
                                <p:stCondLst><p:cond delay="0"/></p:stCondLst>
                                <p:childTnLst>
                                  <p:cmd type="call" cmd="playFrom(0.0)">
                                    <p:cBhvr>
                                      <p:cTn id="6" dur="indefinite" fill="hold"/>
                                      <p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>
                                    </p:cBhvr>
                                  </p:cmd>
                                </p:childTnLst>
                              </p:cTn>
                            </p:par>
                          </p:childTnLst>
                        </p:cTn>
                      </p:par>
                    </p:childTnLst>
                  </p:cTn>
                </p:par>
              </p:childTnLst>
            </p:cTn>
            <p:prevCondLst>
              <p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond>
            </p:prevCondLst>
            <p:nextCondLst>
              <p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond>
            </p:nextCondLst>
          </p:seq>
          <p:video>
            <p:cMediaNode vol="80000">
              <p:cTn id="7" fill="hold" display="0" masterRel="sameClick">
                <p:stCondLst><p:cond delay="indefinite"/></p:stCondLst>
              </p:cTn>
              <p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>
            </p:cMediaNode>
          </p:video>
        </p:childTnLst>
      </p:cTn>
    </p:par>
  </p:tnLst>
</p:timing>'''.strip()
    new_timing = etree.fromstring(timing_xml)
    sld = slide._element
    existing = sld.find(qn('p:timing'))
    if existing is not None:
        sld.replace(existing, new_timing)
    else:
        sld.append(new_timing)


def _insert_movie_fit(slide, mp4_path: str, poster_path,
                      left: float, top: float,
                      width: float, height: float,
                      mime_type: str = 'video/mp4') -> None:
    """
    Low-level: embed MP4 preserving aspect ratio (from poster image), centered
    in the bounding box. Falls back to stretching if no poster or no PIL.

    After insertion, rewrites the slide's timing tree so the video plays on
    the next slide-advance click (rather than requiring a click on the video
    object itself).
    """
    if _PIL_AVAILABLE and poster_path and os.path.exists(poster_path):
        with _PILImage.open(poster_path) as img:
            iw, ih = img.size
        scale = min(width / iw, height / ih)
        fw, fh = iw * scale, ih * scale
        ox = (width - fw) / 2
        oy = (height - fh) / 2
        movie = slide.shapes.add_movie(mp4_path,
            Inches(left + ox), Inches(top + oy),
            Inches(fw), Inches(fh),
            poster_frame_image=poster_path,
            mime_type=mime_type)
    else:
        movie = slide.shapes.add_movie(mp4_path,
            Inches(left), Inches(top), Inches(width), Inches(height),
            poster_frame_image=poster_path,
            mime_type=mime_type)
    _bind_video_to_advance_click(slide, movie)


def _ensure_mp4_frame0(mp4_path: str) -> str | None:
    """
    Return a path to a frame-0 PNG of the given MP4, generating it if needed.
    Used both as a poster image for add_movie() and as the still fallback in
    flat-mode builds. Returns None if frame extraction is unavailable
    (no moviepy / PIL / or any failure).
    """
    if not os.path.exists(mp4_path):
        return None
    stem       = os.path.splitext(os.path.basename(mp4_path))[0]
    frame_path = os.path.join(VIDEOS, f'gen_{stem}_frame0.png')
    if (os.path.exists(frame_path) and
            os.path.getmtime(frame_path) > os.path.getmtime(mp4_path)):
        return frame_path
    try:
        from moviepy import VideoFileClip
    except ImportError:
        return None
    try:
        with VideoFileClip(mp4_path) as clip:
            clip.save_frame(frame_path, t=0)
        return frame_path
    except Exception as e:
        print(f'  Frame-0 extract failed for {os.path.basename(mp4_path)}: {e}')
        return None


def add_mp4_or_placeholder(slide, filename: str, label: str,
                           left: float, top: float,
                           width: float, height: float,
                           still_fallback: str = None) -> None:
    """
    Embed assets/videos/<filename> as a video shape. The slide's timing tree
    is rewritten (via _bind_video_to_advance_click in _insert_movie_fit) so
    the video plays on the next slide-advance click — the presenter does NOT
    need to click on the video object itself.

    Poster source: the MP4's frame 0 extracted via moviepy and cached to
    gen_<stem>_frame0.png. The same frame doubles as the flat-pptx fallback.

    still_fallback: optional filename inside images/demo/ used as the flat
    backup (and as the poster, if the MP4 is missing or frame extraction
    isn't available). Pass the demo PNG that maps to this video step.

    In flat mode (_FLAT_MODE=True) inserts a still image instead of an MP4,
    preferring still_fallback over the extracted frame 0.
    """
    mp4_path = os.path.join(VIDEOS, filename)
    fallback = (os.path.join(DEMO_IMG, still_fallback)
                if still_fallback else None)

    if _FLAT_MODE:
        if fallback and os.path.exists(fallback):
            _insert_image_fit(slide, fallback, left, top, width, height)
            return
        frame = _ensure_mp4_frame0(mp4_path)
        if frame:
            _insert_image_fit(slide, frame, left, top, width, height)
            return
        add_image_placeholder(slide,
            f'{label}\n(flat mode: no still available)',
            left, top, width, height)
        return

    if not os.path.exists(mp4_path):
        # No MP4 — try the supplied still, else placeholder.
        if fallback and os.path.exists(fallback):
            _insert_image_fit(slide, fallback, left, top, width, height)
        else:
            add_image_placeholder(slide, label, left, top, width, height)
        return

    poster = _ensure_mp4_frame0(mp4_path) or fallback
    poster_arg = poster if poster and os.path.exists(poster) else None
    _insert_movie_fit(slide, mp4_path, poster_arg, left, top, width, height)


def add_ref_column(slide, sections, left: float, top: float,
                   width: float, height: float) -> None:
    """
    Render a reference column with section headers and (title, url) entries.
    sections: list of (header_text, [(title, url_or_note), ...])
    """
    txBox = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    tf = txBox.text_frame
    tf.word_wrap = True
    first = True
    for header, refs in sections:
        if not first:
            spacer = tf.add_paragraph()
            spacer.space_before = Pt(4)
        para = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        run = para.add_run()
        run.text = header
        run.font.size = Pt(12)
        run.font.bold = True
        run.font.color.rgb = BLUE
        for title, url in refs:
            p1 = tf.add_paragraph()
            p1.space_before = Pt(2)
            r1 = p1.add_run()
            r1.text = title
            r1.font.size = Pt(11)
            r1.font.bold = False
            r1.font.color.rgb = BLACK
            p2 = tf.add_paragraph()
            p2.space_before = Pt(0)
            r2 = p2.add_run()
            r2.text = '    ' + url
            r2.font.size = Pt(9)
            r2.font.italic = True
            r2.font.color.rgb = GRAY_MID


def add_image_fit(slide, filename: str, label: str,
                  cell_left: float, cell_top: float,
                  cell_w: float, cell_h: float,
                  base_dir: str = None) -> None:
    """
    Insert image from <base_dir>/<filename> preserving aspect ratio,
    centered in the cell. If base_dir is omitted, searches the standard
    image dirs (demo / news / memes / generated). Falls back to a gray
    labeled placeholder if missing.
    """
    if base_dir is not None:
        candidates = [os.path.join(base_dir, filename)]
    else:
        candidates = [os.path.join(d, filename) for d in
                      (DEMO_IMG, NEWS_IMG, MEME_IMG, GENERATED)]
    for path in candidates:
        if os.path.exists(path):
            _insert_image_fit(slide, path, cell_left, cell_top, cell_w, cell_h)
            return
    add_image_placeholder(slide, label, cell_left, cell_top, cell_w, cell_h)


# ── Build ─────────────────────────────────────────────────────────────────

def build(prs: Presentation) -> None:

    # ── Slide 0: Title ────────────────────────────────────────────────────
    s = add_slide(prs, 'Title Black')
    set_title(s, 'AI: Slop or Taking Our Jobs?')
    set_subtitle(s, "One Engineer's Honest Take, Porting Dashboards with Gen AI")

    # [NO SLIDE] — Audience poll happens here; see talk_script.md

    # ── Slide 1: Hook Q1 — AI is taking your job ─────────────────────────
    # Three headline screenshot placeholders along the bottom.
    # Replace gray boxes in PowerPoint with actual screenshots.
    # Suggested headlines (search & screenshot):
    #   NYT:       "A.I. Could Soon Replace the 'Knowledge Worker'" (2023-03-29)
    #   WSJ:       "Could AI Take Over Your Job?" (various 2023/2024)
    #   The Guardian: "AI could replace equivalent of 300m jobs" (2023-03-28)
    s = add_slide(prs, 'Blank')
    add_text_box(s,
        'How many of you have read a headline like one of these?',
        left=0.5, top=0.3, width=12.3, height=0.7,
        font_size=18, bold=False, color=GRAY_MID, align=PP_ALIGN.CENTER,
    )
    add_text_box(s,
        '"How many of you have read a headline saying\nAI is going to take your job?"',
        left=0.5, top=0.9, width=12.3, height=1.6,
        font_size=30, bold=True, color=BLACK, align=PP_ALIGN.CENTER,
    )
    # Layout: 2×2 grid of job headlines (left), Anthropic figure (right).
    # Each image is fit preserving its original aspect ratio, centered in its cell.
    _S2_LEFT   = 0.30   # left margin
    _S2_TOP    = 2.60   # below header text
    _S2_GRIDW  = 8.25   # width of the 2×2 grid
    _S2_ANTHRW = 4.00   # Anthropic figure width
    _S2_GAP    = 0.18   # gap between grid and Anthropic figure
    _S2_TOTALH = 4.65   # total image area height
    _S2_CGAP   = 0.15   # column gap
    _S2_RGAP   = 0.15   # row gap
    _col_w = (_S2_GRIDW - _S2_CGAP) / 2
    _row_h = (_S2_TOTALH - _S2_RGAP) / 2

    grid_images_s2 = [
        ('Jobs_BBC.png',      'BBC — "AI could replace 300m jobs"'),
        ('Jobs_Atlantic.png', 'The Atlantic — "America Isn\'t Ready for What AI Will Do to Jobs"'),
        ('Jobs_Fortune.png',  'Fortune — "Anthropic: Great Recession for white-collar workers"'),
        ('Jobs_NYT.png',      'NY Times — "How Fast Can A.I. Change the Workplace?"'),
    ]
    for i, (filename, label) in enumerate(grid_images_s2):
        row, col = divmod(i, 2)
        cell_left = _S2_LEFT + col * (_col_w + _S2_CGAP)
        cell_top  = _S2_TOP  + row * (_row_h + _S2_RGAP)
        add_image_fit(s, filename, label, cell_left, cell_top, _col_w, _row_h)

    # Anthropic figure to the right of the grid, spanning full image height
    add_image_fit(s, 'Jobs_Anthropic.png',
        'Anthropic — "Labor market impacts of AI" (Figure)',
        _S2_LEFT + _S2_GRIDW + _S2_GAP, _S2_TOP, _S2_ANTHRW, _S2_TOTALH)

    # ── Slide 2: Hook Q2 — This is slop ──────────────────────────────────
    # Suggested headlines:
    #   The Atlantic: "The Internet Is Becoming an AI Slop Machine" (2024-05)
    #   NY Times:     "When A.I. Chatbots Hallucinate" (2023-05-01)
    #   Wired:        "AI-Generated Content Is Polluting the Web" (2024)
    s = add_slide(prs, 'Blank')
    add_text_box(s,
        'How many of you have read a headline like one of these?',
        left=0.5, top=0.3, width=12.3, height=0.7,
        font_size=18, bold=False, color=GRAY_MID, align=PP_ALIGN.CENTER,
    )
    add_text_box(s,
        '"How many of you have tried an AI tool and thought —\nthis is slop, this isn\'t ready?"',
        left=0.5, top=0.9, width=12.3, height=1.6,
        font_size=30, bold=True, color=BLACK, align=PP_ALIGN.CENTER,
    )
    # Layout: 2×2 grid of slop headlines, centered across the full slide width.
    # Each image is fit preserving its original aspect ratio, centered in its cell.
    _S3_LEFT   = 0.30   # left margin
    _S3_TOP    = 2.60   # below header text
    _S3_GRIDW  = 12.73  # full usable width
    _S3_TOTALH = 4.65   # total image area height
    _S3_CGAP   = 0.20   # column gap
    _S3_RGAP   = 0.15   # row gap
    _col_w3 = (_S3_GRIDW - _S3_CGAP) / 2
    _row_h3 = (_S3_TOTALH - _S3_RGAP) / 2

    slop_images = [
        ('Slop_NPR.png',   'NPR — "How AI slop is clogging your brain"'),
        ('Slop_PC.png',    'PC Magazine — "More Than 50% of Articles Online Are AI-Generated"'),
        ('Slop_NYT.png',   'NY Times — "When A.I. Chatbots Hallucinate"'),
        ('Slop_Forbs.png', 'Forbes — "Slop \'Til You Drop: Why More Content Is Killing Credibility"'),
    ]
    for i, (filename, label) in enumerate(slop_images):
        row, col = divmod(i, 2)
        cell_left = _S3_LEFT + col * (_col_w3 + _S3_CGAP)
        cell_top  = _S3_TOP  + row * (_row_h3 + _S3_RGAP)
        add_image_fit(s, filename, label, cell_left, cell_top, _col_w3, _row_h3)

    # ── Slide 3: Gartner — Not apocalypse, chaos ─────────────────────────
    # Thesis-pivot slide between the two hooks (Q1 jobs / Q2 slop) and the
    # rest of the talk. Single quote, attribution, otherwise empty so the
    # line lands.
    s = add_slide(prs, 'Blank')
    # Quote: two centered lines, "chaos" emphasized in BLUE via inline run.
    quote_box = s.shapes.add_textbox(
        Inches(0.5), Inches(2.5), Inches(12.33), Inches(2.4))
    tf = quote_box.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    p1.alignment = PP_ALIGN.CENTER
    r1 = p1.add_run()
    r1.text = '“AI won’t trigger a jobs apocalypse —'
    r1.font.size = Pt(36); r1.font.bold = True; r1.font.color.rgb = BLACK
    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    r2a = p2.add_run()
    r2a.text = 'it will unleash job '
    r2a.font.size = Pt(36); r2a.font.bold = True; r2a.font.color.rgb = BLACK
    r2b = p2.add_run()
    r2b.text = 'chaos'
    r2b.font.size = Pt(36); r2b.font.bold = True; r2b.font.color.rgb = BLUE
    r2c = p2.add_run()
    r2c.text = '.”'
    r2c.font.size = Pt(36); r2c.font.bold = True; r2c.font.color.rgb = BLACK
    # Attribution: italic dark blue, smaller, centered below.
    attr_box = s.shapes.add_textbox(
        Inches(0.5), Inches(5.4), Inches(12.33), Inches(0.6))
    atf = attr_box.text_frame
    ap = atf.paragraphs[0]
    ap.alignment = PP_ALIGN.CENTER
    ar = ap.add_run()
    ar.text = '— Gartner, 2025 AI Report'
    ar.font.size = Pt(20); ar.font.italic = True; ar.font.color.rgb = DARK_BLUE

    # ── Slide 4: xkcd 1319 — Automation ──────────────────────────────────
    # Replace the gray box in PowerPoint with the xkcd comic image.
    # Download: https://imgs.xkcd.com/comics/automation.png
    # Attribution line is baked in below; keep it visible on the slide.
    s = add_slide(prs, 'Blank')
    add_image_or_placeholder(s, 'xkcd_1319.png',
        'INSERT IMAGE\n\nxkcd #1319 "Automation"\n\n'
        'Download: imgs.xkcd.com/comics/automation.png\n\n'
        'See assets/screenshots/README.txt',
        left=1.5, top=0.4, width=10.3, height=6.3,
    )
    add_text_box(s,
        'xkcd.com/1319  —  CC BY-NC 2.5',
        left=0.3, top=6.9, width=6.0, height=0.4,
        font_size=9, bold=False, color=GRAY_MID, align=PP_ALIGN.LEFT,
    )

    # ── Slide 5: The Job Keeps Moving Up a Layer ─────────────────────────
    # Generated by: python slides/generate_charts.py --mode table
    table_png = os.path.join(_HERE, '../assets/generated/gen_automation_table.png')
    s = add_slide(prs, 'Blank')
    if os.path.exists(table_png):
        s.shapes.add_picture(table_png,
            Inches(0.15), Inches(0.15), Inches(13.0), Inches(6.9))
    else:
        add_image_placeholder(s,
            'CHART: automation_table.png\n\n'
            'Generate with:\n  python slides/generate_charts.py --mode table',
            left=0.15, top=0.15, width=13.0, height=6.9)

    # ── Slide 6: Industry 4.0 progression ────────────────────────────────
    # Hand-drawn staircase — same xkcd sketch vocabulary as the other chart
    # slides. Generated by: python assets/generated/generate_charts.py
    # --mode staircase. Narration carries the argument; slide is the visual.
    staircase_png = os.path.join(_HERE, '../assets/generated/gen_industry_staircase.png')
    s = add_slide(prs, 'Blank')
    if os.path.exists(staircase_png):
        s.shapes.add_picture(staircase_png,
            Inches(0.15), Inches(0.15), Inches(13.0), Inches(6.9))
    else:
        add_image_placeholder(s,
            'CHART: gen_industry_staircase.png\n\n'
            'Generate with:\n  python assets/generated/generate_charts.py --mode staircase',
            left=0.15, top=0.15, width=13.0, height=6.9)

    # ── Slide 7: xkcd #974 — The General Problem (Bridge opener) ────────
    # Opens the Bridge section. The gag (engineer builds a general tool
    # instead of passing the salt) acknowledges the over-generalize
    # instinct, letting the next slide answer "why is porting worth it?"
    # Download: https://imgs.xkcd.com/comics/the_general_problem.png
    s = add_slide(prs, 'Blank')
    add_image_or_placeholder(s, 'xkcd_974.png',
        'INSERT IMAGE\n\nxkcd #974 "The General Problem"\n\n'
        'Download: imgs.xkcd.com/comics/the_general_problem.png\n\n'
        'Save as: assets/screenshots/xkcd_974.png',
        left=1.5, top=0.4, width=10.3, height=6.3,
    )
    add_text_box(s,
        'xkcd.com/974  —  CC BY-NC 2.5',
        left=0.3, top=6.9, width=6.0, height=0.4,
        font_size=9, bold=False, color=GRAY_MID, align=PP_ALIGN.LEFT,
    )

    # ── Slide 8: Four Reasons (sketch) ──────────────────────────────────
    # Generated by: python slides/generate_charts.py --mode reasons
    # Edit the `reasons` list in generate_charts.py to change copy.
    reasons_png = os.path.join(_HERE, '../assets/generated/gen_reasons_grid.png')
    s = add_slide(prs, 'Blank')
    if os.path.exists(reasons_png):
        s.shapes.add_picture(reasons_png,
            Inches(0.15), Inches(0.15), Inches(13.0), Inches(6.9))
    else:
        add_image_placeholder(s,
            'CHART: gen_reasons_grid.png\n\n'
            'Generate with:\n  python slides/generate_charts.py --mode reasons',
            left=0.15, top=0.15, width=13.0, height=6.9)

    # ── Slide 9: Four Costs (sketch) ────────────────────────────────────
    # Honest-trade-off slide paired with slide 8. Acknowledges the ops
    # footprint (hosting, maintenance, upfront time, governance) so the
    # Reasons slide doesn't read as a sales pitch.
    # Generated by: python slides/generate_charts.py --mode costs
    # Edit the `costs` list in generate_charts.py to change copy.
    costs_png = os.path.join(_HERE, '../assets/generated/gen_costs_grid.png')
    s = add_slide(prs, 'Blank')
    if os.path.exists(costs_png):
        s.shapes.add_picture(costs_png,
            Inches(0.15), Inches(0.15), Inches(13.0), Inches(6.9))
    else:
        add_image_placeholder(s,
            'CHART: gen_costs_grid.png\n\n'
            'Generate with:\n  python slides/generate_charts.py --mode costs',
            left=0.15, top=0.15, width=13.0, height=6.9)

    # ── Slide 10: "Curse of the live coding demo" meme (Demo opener) ───
    # Meme sourced from a r/ProgrammerHumor repost. The overlay/caption
    # creator is still unidentified, but the underlying still is from
    # The Princess Bride (20th Century Fox, 1987, dir. Rob Reiner).
    # Using it here as commentary in an educational talk; attribution
    # below is the minimum needed and keeps fair-use framing honest.
    #   TODO(before May 18): try once more to trace the meme creator;
    #   if traceable, add their credit to the attribution line.
    s = add_slide(prs, 'Blank')
    add_image_or_placeholder(s, 'curse_of_the_live_demo.png',
        'INSERT IMAGE\n\n"Curse of the live coding demo" (meme)\n'
        'Still from The Princess Bride (1987)\n\n'
        'assets/screenshots/curse_of_the_live_demo.png',
        left=1.5, top=0.4, width=10.3, height=6.3,
    )
    add_text_box(s,
        'Still from The Princess Bride (20th Century Fox, 1987); meme creator unidentified',
        left=0.3, top=6.9, width=12.7, height=0.4,
        font_size=9, bold=False, color=GRAY_MID, align=PP_ALIGN.LEFT,
    )

    # ════════════════════════════════════════════════════════════════════
    #  DEMO BLOCK — one slide per demo step (steps 0 through 10).
    #  Each video slide also names its demo PNG so the flat-pptx variant
    #  has a curated still to fall back to. Steps without a hand-curated
    #  PNG fall back to the MP4's extracted frame 0.
    # ════════════════════════════════════════════════════════════════════

    def _demo_video(title: str, mp4_name: str, still_name: str = None,
                    label: str = None) -> None:
        """Single-image demo slide with title and a click-to-play MP4 (or
        still in flat mode). still_name is a filename inside images/demo/."""
        s = add_slide(prs, 'Blank')
        add_text_box(s, title, left=0.5, top=0.3, width=12.33, height=0.6,
                     font_size=24, bold=True, color=BLUE)
        add_mp4_or_placeholder(
            s, mp4_name,
            label or f'[ MP4: {mp4_name} ]',
            left=0.5, top=1.0, width=12.33, height=5.8,
            still_fallback=still_name,
        )

    def _demo_still(title: str, png_name: str, label: str = None) -> None:
        """Single-image demo slide where the asset is a still PNG."""
        s = add_slide(prs, 'Blank')
        add_text_box(s, title, left=0.5, top=0.3, width=12.33, height=0.6,
                     font_size=24, bold=True, color=BLUE)
        add_image_or_placeholder(
            s, png_name,
            label or f'[ IMAGE: {png_name} ]',
            left=0.5, top=1.0, width=12.33, height=5.8,
            base_dir=DEMO_IMG,
        )

    def _full_chart(png_name: str, mode_hint: str) -> None:
        """Full-bleed chart slide for generated PNGs (stats tables, summary)."""
        path = os.path.join(GENERATED, png_name)
        s = add_slide(prs, 'Blank')
        if os.path.exists(path):
            s.shapes.add_picture(path,
                Inches(0.15), Inches(0.15), Inches(13.0), Inches(6.9))
        else:
            add_image_placeholder(s,
                f'CHART: {png_name}\n\n'
                f'Generate with:\n  '
                f'python assets/generated/generate_charts.py --mode {mode_hint}',
                left=0.15, top=0.15, width=13.0, height=6.9)

    # ── Slide 11: Step 0a — Source Spotfire dashboard ────────────────────
    _demo_video('Starting Point: A Familiar Dashboard',
                '0_spotfire.mp4', '0_spotfire.png')

    # ── Slide 12: Step 0b — Prompt template summary table ────────────────
    # Generated by: python assets/generated/generate_charts.py --mode template-summary
    _full_chart('gen_template_summary.png', 'template-summary')

    # ── Slide 13: Step 0c — Walk through prompt template ─────────────────
    _demo_video('The Prompt Template', '0_prompt_template.mp4')

    # ── Slide 14: Step 1 — Building the prompt ───────────────────────────
    _demo_video('Running the Prompt', '1_prompt.mp4', '1_prompt.png')

    # ── Slide 15: Step 2 — What Claude Asked (still, lead) ───────────────
    # Lead with the static highlighted-questions still so the audience reads
    # the actual questions first; the video that follows then shows them
    # appearing live in Claude's response.
    _demo_still('What Claude Asked', '2_questions.png')

    # ── Slide 16: Step 2b — Clarifying questions (video) ─────────────────
    _demo_video("Claude's First Response: Clarifying Questions",
                '2_response.mp4', '2_response.png')

    # ── Slide 17: Step 2c — Design Q&A (questions + response, stacked) ───
    s = add_slide(prs, 'Blank')
    add_text_box(s, 'Designing the App',
                 left=0.5, top=0.3, width=12.33, height=0.6,
                 font_size=24, bold=True, color=BLUE)
    add_image_or_placeholder(s, '3_design_questions.png',
        '[ design_questions.png missing ]',
        left=0.5, top=1.0, width=12.33, height=4.8,
        base_dir=DEMO_IMG)
    add_image_or_placeholder(s, '3_design_response.png',
        '[ design_response.png missing ]',
        left=0.5, top=5.95, width=12.33, height=1.4,
        base_dir=DEMO_IMG)

    # ── Slide 18: Step 2d — Agent design response (selection key) ────────
    # Concrete design call-out: the agent came back arguing parameters
    # don't belong in the selection key — only record identity does.
    _demo_still('Design Decision: Selection Key', '3_design_agent_response.png')

    # ── Slide 19: Step 3 — Part A Design ─────────────────────────────────
    _demo_video('Part A: Design', '3_design.mp4', '3_design.png')

    # ── Slide 18: Step 4 — Plan ──────────────────────────────────────────
    _demo_video('Part B: Plan', '4_plan.mp4', '4_plan.png')

    # ── Slide 19: Step 5 — Files ─────────────────────────────────────────
    # (The static Requirements File slide that used to live here was removed —
    # the requirements work is covered by the Plan video alongside.)
    _demo_video('Delivering Files One at a Time', '5_files.mp4', '5_files.png')

    # ── Slide 20: Step 6 — Data smoke test ───────────────────────────────
    _demo_video('Smoke-testing the Data Layer', '6_data_smoke_test.mp4')

    # ── Slide 21: Step 7 — Run the app ───────────────────────────────────
    _demo_video('Running the App', '7_run.mp4')

    # ── Slide 22: Build stats table ──────────────────────────────────────
    # Stats land BEFORE the Initial Dash demo so the audience reads the
    # numbers first ("here's what the build cost") and then sees the
    # working app that came out of it. Same pattern used for the bug-fix
    # and polish phases below.
    # Generated by: python assets/generated/generate_charts.py --mode session-build
    _full_chart('gen_session_build.png', 'session-build')

    # ── Slide 23: Step 8 — Initial Dash demo ─────────────────────────────
    _demo_video('Initial Dash Demo', '8_dash_demo.mp4')

    # ── Slides 24-26: Step 9 — Debug arc (three sequential stills) ───────
    # No MP4 for this step; the three PNGs walk through the bug, the
    # fix attempt, and the result.
    _demo_still('Debug: The Selection-Flash Bug', '9_debug.png')
    # Slide 9b shows the per-turn summary screenshot — each iteration ends
    # with the dev server being rebuilt and re-tested before moving on.
    _demo_still('Debug: Iterating on the Fix (each turn rebuilds the app)',
                '9_debug2.png')
    # Slide 9c — turn count is the literal number of turns in
    # session_stats_bugfix.csv (raw, not the audience-facing summary).
    _demo_still('Debug: Resolved (after 17 turns)', '9_debug_result.png')

    # ── Slide 26: Bug-fix stats table ────────────────────────────────────
    # Stats land BEFORE the final selection demo so the audience reads the
    # numbers first ("look how much that took") and then sees the working
    # cross-chart selection that came out of it.
    # Generated by: python assets/generated/generate_charts.py --mode session-bugfix
    _full_chart('gen_session_bugfix.png', 'session-bugfix')

    # ── Slide 27: Step 10 — Final selection demo ─────────────────────────
    _demo_video('Cross-chart Selection: Final', '10_select_demo.mp4')

    # ── Slide 28: Polish stats table ─────────────────────────────────────
    # Stats land BEFORE the density-jitter close-up so the audience sees the
    # full polish phase ("here's everything we tweaked") and then we zoom
    # in on the most visually interesting iteration.
    # Generated by: python assets/generated/generate_charts.py --mode session-polish
    _full_chart('gen_session_polish.png', 'session-polish')

    # ── Slide 29: Density jitter polish ──────────────────────────────────
    # Concrete close-up of one polish iteration. Before/after stills live
    # in images/demo/ as box_pre.png and box_post.png.
    s = add_slide(prs, 'Blank')
    add_text_box(s, 'Polish: Density-shaped Jitter',
                 left=0.5, top=0.3, width=12.33, height=0.6,
                 font_size=24, bold=True, color=BLUE)
    # Pre / Post column labels above the images
    add_text_box(s, 'Pre',
        left=0.5, top=1.1, width=6.1, height=0.5,
        font_size=18, bold=True, color=BLUE, align=PP_ALIGN.CENTER)
    add_text_box(s, 'Post',
        left=6.75, top=1.1, width=6.1, height=0.5,
        font_size=18, bold=True, color=BLUE, align=PP_ALIGN.CENTER)
    # Before / After box-plot frames
    add_image_or_placeholder(s, 'box_pre.png',
        '[ PRE: box_pre.png — box-plot scatter pre-jitter ]',
        left=0.5, top=1.7, width=6.1, height=5.1,
        base_dir=DEMO_IMG)
    add_image_or_placeholder(s, 'box_post.png',
        '[ POST: box_post.png — density sina-jitter applied ]',
        left=6.75, top=1.7, width=6.1, height=5.1,
        base_dir=DEMO_IMG)

    # ── Slide 31: Honest Take (closing reflection) ──────────────────────
    # Two-column reflection: 4 bullets left ("Working with it"), 3 bullets
    # right ("Making it better"). Bold blue lead + black body per bullet,
    # matching the visual style of the Why-a-Template appendix slide so the
    # closing-block reflection slides read as a pair.
    s = add_slide(prs, 'Blank')
    add_text_box(s, 'Honest Take',
        left=0.5, top=0.3, width=12.33, height=0.6,
        font_size=24, bold=True, color=BLUE)

    _ht_left_bullets = [
        ("It works, but it's a collaboration.",
         "Not a button. You hold the agent's hand."),
        ("The prompt is rarely right the first time.",
         "Iterate on the prompt, not just on the app."),
        ("Engineering judgment still earns its keep.",
         "Knowing what to verify, when to push back."),
        ("Specificity up front kills debug arcs later.",
         "Saves time, saves tokens."),
    ]
    _ht_right_bullets = [
        ("Ask the agent to help fill out the template.",
         "Paste a screenshot, get the chart inventory back."),
        ("The same pattern builds apps from scratch.",
         "Describe what you want, not what you have."),
        ("It compounds with every model release.",
         "Same prompt, sharper app. You ride the capability curve for free."),
    ]

    # Column headers
    add_text_box(s, 'Working with it',
        left=0.50, top=1.05, width=6.00, height=0.45,
        font_size=18, bold=True, color=BLUE, align=PP_ALIGN.LEFT)
    add_text_box(s, 'Making it better',
        left=6.85, top=1.05, width=6.00, height=0.45,
        font_size=18, bold=True, color=BLUE, align=PP_ALIGN.LEFT)

    def _ht_render_column(bullets, col_left):
        """Render a column of (head, body) bullets at a fixed left margin.
        Spacing is tuned so 4 bullets fit comfortably above the slide
        bottom at ~6.5 inches; 3 bullets leave breathing room."""
        y = 1.65
        for head, body in bullets:
            add_text_box(s, head,
                left=col_left, top=y, width=6.00, height=0.42,
                font_size=14, bold=True, color=DARK_BLUE, align=PP_ALIGN.LEFT)
            add_text_box(s, body,
                left=col_left, top=y + 0.42, width=6.00, height=0.70,
                font_size=12, bold=False, color=BLACK, align=PP_ALIGN.LEFT)
            y += 1.20

    _ht_render_column(_ht_left_bullets,  col_left=0.50)
    _ht_render_column(_ht_right_bullets, col_left=6.85)

    # ── Slide 32: Take This Home ────────────────────────────────────
    # Two-column layout: bold-lead bullets describing what's in the repo
    # on the left; QR code (gen_qr_repo.png) + URL on the right so
    # attendees can scan or type the URL during the closing minute.
    # Mirrors the Honest Take styling — bold blue lead + black body line
    # per bullet — so the two closing-block reflection slides read as a
    # pair.
    s = add_slide(prs, 'Blank')
    add_text_box(s, 'Take This Home',
                 left=0.5, top=0.3, width=12.33, height=0.6,
                 font_size=24, bold=True, color=BLUE)
    add_text_box(s,
        'Everything from this talk, in one public repo.',
        left=0.5, top=1.0, width=12.33, height=0.5,
        font_size=16, bold=False, color=BLACK, align=PP_ALIGN.LEFT)

    _tth_bullets = [
        ('The prompt template',
         'Structured Claude instructions with section explainers.'),
        ('A filled example',
         'The actual prompt that built today\'s demo — copy and adapt.'),
        ('Working dashboard code + sample data',
         'Plotly Dash app, design.md, plan.md, requirements.txt — all of it.'),
        ('These slides and the speaker script',
         'Including the build script that regenerates the deck from source.'),
        ('Apache 2.0',
         'Use it, modify it, ship it.'),
    ]
    _y = 1.75
    for head, body in _tth_bullets:
        add_text_box(s, head,
            left=0.5, top=_y, width=7.8, height=0.4,
            font_size=15, bold=True, color=DARK_BLUE, align=PP_ALIGN.LEFT)
        add_text_box(s, body,
            left=0.5, top=_y + 0.38, width=7.8, height=0.5,
            font_size=12, bold=False, color=BLACK, align=PP_ALIGN.LEFT)
        _y += 1.05

    # QR + URL on the right
    add_image_or_placeholder(s, 'gen_qr_repo.png',
        '[ QR: gen_qr_repo.png — run generate_charts.py --mode qr-repo ]',
        left=8.85, top=1.7, width=4.0, height=4.0,
        base_dir=GENERATED)
    add_text_box(s, 'github.com/openafox/csmantech-2026',
        left=8.5, top=5.85, width=4.7, height=0.5,
        font_size=14, bold=True, color=BLUE, align=PP_ALIGN.CENTER)
    add_text_box(s, 'Scan or visit',
        left=8.5, top=6.35, width=4.7, height=0.4,
        font_size=11, bold=False, color=GRAY_MID, align=PP_ALIGN.CENTER)

    # ── Slide 33: Answer the title question ─────────────────────────────
    # Closing callback to the opening hook. Text (quote + CTA) sits above
    # the all_wafers_and_tests screenshot — visual callback to the built
    # dashboard closes the loop on the demo narrative.
    s = add_slide(prs, 'Blank')
    add_text_box(s,
        "\"Not slop. Not taking your job. It's the next accelerator "
        "on a ramp you've been climbing for thirty years.\"",
        left=0.5, top=0.3, width=12.33, height=1.1,
        font_size=22, bold=True, color=BLACK, align=PP_ALIGN.CENTER)
    add_text_box(s,
        'Pick one dashboard. When the time is right, try it.',
        left=0.5, top=1.45, width=12.33, height=0.6,
        font_size=16, bold=False, color=BLUE, align=PP_ALIGN.CENTER)
    add_image_or_placeholder(s, 'all_wafers_and_tests.png',
        '[ SCREENSHOT: all_wafers_and_tests.png ]',
        left=0.5, top=2.2, width=12.33, height=4.8)

    # ── Slide 34: Closing ────────────────────────────────────────────────
    # Native closing layout + a small QR overlay so attendees can scan
    # the repo during the Q&A window (slide stays up for ~12 minutes).
    s = add_slide(prs, 'Closing 1')
    add_image_or_placeholder(s, 'gen_qr_repo.png',
        '[ QR: gen_qr_repo.png ]',
        left=10.9, top=4.5, width=2.0, height=2.0,
        base_dir=GENERATED)
    add_text_box(s, 'github.com/openafox/csmantech-2026',
        left=9.5, top=6.65, width=3.83, height=0.35,
        font_size=10, bold=True, color=BLUE, align=PP_ALIGN.CENTER)

    # ════════════════════════════════════════════════════════════════════
    #  APPENDIX — not presented live; available for Q&A and download
    # ════════════════════════════════════════════════════════════════════

    # ── Slide 35: References & Credits ───────────────────────────────────
    s = add_slide(prs, 'Blank')
    add_text_box(s, 'References & Credits',
        left=0.35, top=0.18, width=12.6, height=0.55,
        font_size=22, bold=True, color=BLACK, align=PP_ALIGN.LEFT,
    )
    add_ref_column(s, [
        ('AI & Jobs (Slide 3)', [
            ('"AI could replace equivalent of 300 million jobs" — BBC, Mar 2023',
             'bbc.com/news/technology-65102150'),
            ('"America Isn\'t Ready for What AI Will Do to Jobs" — The Atlantic, Mar 2026',
             'theatlantic.com/magazine/2026/03/ai-economy-labor-market-transformation/685731/'),
            ('"A Great Recession for white-collar workers is absolutely possible" — Fortune, Mar 2026',
             'fortune.com/2026/03/06/ai-job-losses-report-anthropic-research'),
            ('"How Fast Can A.I. Change the Workplace?" — NY Times, Feb 2026',
             'nytimes.com/2026/02/14/opinion/ai-jobs-employment.html'),
            ('"Labor market impacts of AI: A new measure and early evidence" — Anthropic, Mar 2026',
             'anthropic.com/research/labor-market-impacts'),
        ]),
    ], left=0.35, top=0.85, width=6.2, height=2.80)
    add_ref_column(s, [
        ('AI Criticism / Slop (Slide 4)', [
            ('"How AI slop is clogging your brain" — NPR, Sep 2025',
             'npr.org/2025/09/08/nx-s1-5528762/ai-slop-attention-economy'),
            ('"More Than 50% of Articles Online Are Now AI-Generated" — PC Magazine, Oct 2025',
             'pcmag.com/news/slop-central-more-than-50-of-articles-online-are-now-ai-generated'),
            ('"When A.I. Chatbots Hallucinate" — NY Times, May 2023',
             'nytimes.com/2023/05/01/business/ai-chatbots-hallucination.html'),
            ('"Slop \'Til You Drop: Why More Content Is Killing Credibility" — Forbes, Dec 2025',
             'forbes.com/councils/forbesfinancecouncil/2025/12/04/'
             'ai-slop-til-you-drop-why-more-content-is-killing-credibility/'),
        ]),
    ], left=6.78, top=0.85, width=6.2, height=2.80)
    # Tools / production credits — packed in just below the headline columns
    # so the section sits in the upper half of the slide instead of pinned
    # to the very bottom. ScreenToGif is the screen-capture tool used for
    # every demo MP4; the *.stg files in assets/videos/ are its source files.
    add_ref_column(s, [
        ('Tools', [
            ('ScreenToGif — screen recording for every demo MP4',
             'screentogif.com'),
            ('Plotly Dash — Python web app framework used in the build',
             'dash.plotly.com'),
            ('Claude Code (Anthropic) — CLI agent used for the demo session',
             'anthropic.com/claude-code'),
        ]),
    ], left=0.35, top=3.85, width=12.6, height=1.50)

    # ── Slide 36: It's Not One Skill — It's Five (backup / Q&A) ──────────
    # Anticipates the "why didn't you wrap this as a Claude Code skill?"
    # question. Honest answer: the eight prompt sections decompose into
    # ~5 distinct skills plus a CLAUDE.md memory entry, not one clean
    # skill wrapper. Left side: reasoning. Right side: section-to-skill
    # decomposition table.
    s = add_slide(prs, 'Blank')
    add_text_box(s, "It's Not One Skill — It's Five (and a CLAUDE.md)",
        left=0.35, top=0.18, width=12.6, height=0.65,
        font_size=22, bold=True, color=BLACK, align=PP_ALIGN.LEFT,
    )
    # Left column: reasoning bullets
    _bullet_y = 1.15
    _bullets = [
        ('One template, one artifact.',
         'Markdown ships everywhere — claude.ai, Code, API, another vendor, '
         'a notebook. Fastest to draft, fastest to share.'),
        ("A skill version isn't one skill.",
         "It's five — see the table. Plus Standing Instructions (#2), "
         'which belong in CLAUDE.md, not a skill at all.'),
        ('Each piece has its own trigger.',
         'Scoping fires on "build a dashboard." Data-discovery fires on '
         "unfamiliar data. They don't always co-occur, so bundling them "
         'into one skill would mis-fire.'),
        ('Skills can chain.',
         'A scoping skill can end with "now invoke data-discovery." The '
         "constellation works — it's just not a single package to hand "
         'someone in a talk.'),
    ]
    for i, (head, body) in enumerate(_bullets):
        y = _bullet_y + i * 1.25
        add_text_box(s, head,
            left=0.50, top=y, width=6.0, height=0.35,
            font_size=14, bold=True, color=DARK_BLUE, align=PP_ALIGN.LEFT)
        add_text_box(s, body,
            left=0.50, top=y + 0.36, width=6.0, height=0.85,
            font_size=11, bold=False, color=BLACK, align=PP_ALIGN.LEFT)

    # Right column: 3-column decomposition table mapping each of the
    # eight prompt-template sections to the skill it would belong to,
    # plus the trigger that would invoke that skill. The visual makes
    # the slide's thesis self-evident: same triggers cluster (scoping,
    # viz-design), and #2 is explicitly not a skill at all.
    _DECOMP = [
        ('Review Before Building', 'scoping',                 'build a dashboard'),
        ('Standing Instructions',  'CLAUDE.md (not a skill)', 'persistent'),
        ('Dashboard Overview',     'scoping',                 'build a dashboard'),
        ('Data Source',            'data-discovery',          'unfamiliar data'),
        ('Chart Inventory',        'viz-design',              'designing charts'),
        ('Interactivity',          'viz-design',              'designing charts'),
        ('Business Logic',         'business-rules',          'calcs + edge cases'),
        ('Output Requirements',    'delivery',                'ready to ship'),
    ]
    _tbl_left   = 7.00
    _tbl_top    = 1.15
    _tbl_width  = 6.00
    _tbl_height = 5.65
    table_shape = s.shapes.add_table(
        rows=len(_DECOMP) + 1, cols=3,
        left=Inches(_tbl_left), top=Inches(_tbl_top),
        width=Inches(_tbl_width), height=Inches(_tbl_height),
    )
    tbl = table_shape.table
    tbl.columns[0].width = Inches(1.7)
    tbl.columns[1].width = Inches(2.0)
    tbl.columns[2].width = Inches(2.3)
    # Header row — bold, blue, larger
    for col, header_text in enumerate(['Section', 'Skill', 'Trigger']):
        hdr_cell = tbl.cell(0, col)
        hdr_cell.text = header_text
        for para in hdr_cell.text_frame.paragraphs:
            para.alignment = PP_ALIGN.CENTER
            for run in para.runs:
                run.font.size = Pt(14)
                run.font.bold = True
                run.font.color.rgb = WHITE
        hdr_cell.fill.solid()
        hdr_cell.fill.fore_color.rgb = DARK_BLUE
    # Body rows — numbered section names, alternating row band
    for i, (section, skill, trigger) in enumerate(_DECOMP, start=1):
        row_fill = GRAY_LIGHT if i % 2 == 0 else WHITE
        for col, text in enumerate([f'{i}. {section}', skill, trigger]):
            cell = tbl.cell(i, col)
            cell.text = text
            for para in cell.text_frame.paragraphs:
                para.alignment = PP_ALIGN.LEFT
                for run in para.runs:
                    run.font.size = Pt(11)
                    run.font.bold = False
                    run.font.color.rgb = BLACK
            cell.fill.solid()
            cell.fill.fore_color.rgb = row_fill


# ── Speaker notes ─────────────────────────────────────────────────────────
#
# Short reminders shown in PowerPoint's Presenter View — verbatim quotes,
# question prompts, gesture cues, and key numbers. Indexed 0-based to match
# the slide map docstring at the top of this file. Skipped slides (35, 36)
# are appendix material and don't need notes.

_SLIDE_NOTES = {
    0: (
        "Open: thanks to previous speakers + organizers.\n"
        "Lunch line. Name the elephant on the slide.\n"
        "→ pivot straight to the audience poll."
    ),
    1: (
        "Headlines aren't fake — they're INCOMPLETE.\n"
        "Riff on Anthropic's Economic Index / labor-impacts report:\n"
        "real Gen-AI usage is a narrow slice; gap between\n"
        "what's possible and what's deployed."
    ),
    2: (
        "\"Two completely opposite reactions, both grounded in real\n"
        "experiences. I have had both of them. So which one is right?\"\n"
        "→ pivot to Gartner."
    ),
    3: (
        "GARTNER QUOTE (read verbatim from slide):\n"
        "\"AI won't trigger a jobs apocalypse —\n"
        " it will unleash job chaos.\"\n"
        "— Gartner, 2025 AI Report\n\n"
        "Not apocalypse. CHAOS. Messy, real, hard to predict.\n"
        "Engineers who figure it out early = more leverage."
    ),
    4: (
        "Wait for the laugh.\n"
        "\"Every engineer in this room has done this.\"\n"
        "Not a bad habit — it's the job description."
    ),
    5: (
        "Gesture down the LEFT column — MES, SPC, Spotfire.\n"
        "Last row = where the work went when everything else got automated.\n"
        "\"Not replacing you. Moving the floor again.\""
    ),
    6: (
        "Credentials beat: built MES, SPC, FDC, R2R loop at Bend fab.\n"
        "PhD piezoelectric materials, came from process side.\n"
        "\"You've been on this ramp for decades.\""
    ),
    7: (
        "\"I'm an engineer. I do this too.\"\n\n"
        "THE DETOUR QUESTION:\n"
        "\"Porting one dashboard takes longer than leaving it in Spotfire.\n"
        " Why is it worth the detour?\""
    ),
    8: (
        "Four boxes: Portability / Extensibility / Transparency / Future-proof.\n"
        "Closing line: \"A web app gets better with each new model.\n"
        "A BI dashboard only moves when you push it.\""
    ),
    9: (
        "\"I don't want to sell you anything that isn't true.\"\n"
        "Hosting / Maintenance / Upfront / Governance.\n"
        "\"Not free. Mostly one-time. Cheaper than most assume.\"\n"
        "Caveat: BI is still right for one-offs (watch Databricks)."
    ),
    10: (
        "\"This is exactly why you're not about to watch me do this live.\"\n"
        "I recorded it. Walk through what happened."
    ),
    11: (
        "\"What we're starting from.\"\n"
        "Goal: turn it into a self-contained Python web app."
    ),
    12: (
        "Section 6 (interactivity) is the most-underspecified,\n"
        "highest-impact section. Get this wrong = rewrite.\n"
        "QR code on the closing slide → full template."
    ),
    13: (
        "Narrate as each highlight appears in the video:\n"
        " 1. Explainer text — customizable, not verbatim\n"
        " 2. Clarifying questions before any code\n"
        " 3. Design + Plan before coding\n"
        " 4. Standing instructions (comments, no surprise features,\n"
        "    error handling)\n\n"
        "Punch: \"Structure forces you to be explicit about\n"
        "things engineers usually leave implicit.\""
    ),
    14: (
        "\"I'm not writing code. I'm writing a description of what I want,\n"
        "in English, with screenshots.\""
    ),
    15: (
        "Static dwelling slide — leads the beat.\n"
        "Walk specific questions if you want; otherwise advance.\n"
        "Selection-granularity is the one that mattered most:\n"
        "die vs wafer wired the entire downstream UX."
    ),
    16: (
        "Video follows the still: same TWELVE clarifying questions,\n"
        "now appearing live in Claude's response.\n"
        "I answered. ~10 minutes.\n"
        "\"Cheapest place to catch a misunderstanding.\""
    ),
    17: (
        "\"Design negotiation continues right up until Part A is written.\"\n"
        "Let the audience scan the screenshots, then advance."
    ),
    18: (
        "Agent's design response — the call-out:\n"
        "PARAMETERS DO NOT BELONG IN THE SELECTION KEY.\n"
        "The key identifies a record (wafer / lot / die);\n"
        "parameters are properties OF that record, not part of identity.\n"
        "Mixing them in = unstable selection across measurement views."
    ),
    19: (
        "Pushed back on cross-chart linking → Claude revised.\n"
        "Design lands as a markdown file in the repo.\n"
        "\"Anyone reading the code later can see what was decided up front.\""
    ),
    20: (
        "Plan = every file, every responsibility, build order,\n"
        "+ pinned requirements.txt.\n"
        "\"Executable contract: design + plan + requirements.\""
    ),
    21: (
        "\"If you can read the comments, you can find the part\n"
        "that needs changing. That's the floor for maintaining this.\""
    ),
    22: (
        "AGENT AUTONOMY — name it: \"I didn't ask for this.\n"
        "It's not in the prompt anywhere.\"\n\n"
        "Why no TDD?\n"
        " 1) Scope — porting one dashboard, not standing up a test suite.\n"
        "    Existing Spotfire = visual diff.\n"
        " 2) I didn't think to. Template grows over time —\n"
        "    next version adds TDD on the data layer.\n\n"
        "Punch: \"A freebie today; promoted to spec next time.\""
    ),
    23: (
        "\"pip install. python app.py.\"\n"
        "Whole runbook. No build step. No deployment yet."
    ),
    24: (
        "16 actual turns (compressed to 8 rows).\n"
        "1h 41m elapsed; ~31m thinking.\n"
        "$47–$253.\n"
        "\"The agent is fast. The bottleneck is the human.\""
    ),
    25: (
        "Same data, same charts. Filters work. Hover works.\n"
        "Selection arrow → cross-chart linking → where things got interesting."
    ),
    26: (
        "Click a die → expect highlight in box plot.\n"
        "Got: SELECTION FLASH — appears, then vanishes. The bug."
    ),
    27: (
        "Each turn is its own build-test cycle.\n"
        "Agent rebuilds the dev server and tests before reporting back.\n"
        "\"We went through this loop a lot.\""
    ),
    28: (
        "Plotly fired a 'cleared selection' BEFORE the new selection landed —\n"
        "the BOUNCE MECHANISM. Fix: signature-based gate in the callback.\n"
        "\"Real debugging takes turns. Not 'one prompt, perfect app.'\""
    ),
    29: (
        "17 turns, 2h 10m elapsed, ~41m thinking.\n"
        "$115–$820 (closer to low end with caching).\n"
        "\"Real debugging took longer than the build. That's the honest number.\""
    ),
    30: (
        "Click die → box plot highlights.\n"
        "Lasso points → corresponding dies light up.\n"
        "Bidirectional, per-record."
    ),
    31: (
        "6 turns, 48m elapsed, ~10m thinking.\n"
        "\"Doesn't matter for correctness. Matters for trust —\n"
        "if the chart looks good, people read it.\"\n"
        "$61–$549."
    ),
    32: (
        "Before: scatter spread uniformly.\n"
        "After: cloud takes the SHAPE of the distribution.\n"
        "Two prompts: one nudge + one pivot."
    ),
    33: (
        "LEFT col — Working with it (4 bullets). Name them, don't read.\n"
        "RIGHT col — Making it better (3 bullets).\n"
        "Specificity-up-front line callbacks the 17-turn debug arc."
    ),
    34: (
        "Whole repo, not just the prompt:\n"
        " • template + section explainers\n"
        " • filled example prompt (built today's demo)\n"
        " • dashboard code + data + design.md/plan.md\n"
        " • slides + speaker script + build script\n"
        " • Apache 2.0\n"
        "\"Tonight if you want.\" Leave slide up briefly."
    ),
    35: (
        "\"I opened with two questions. Is AI taking your job?\n"
        "Is all of this just slop? My honest answer: NEITHER.\"\n\n"
        "Prescription: \"Pick ONE dashboard. Try it when the time is right\n"
        "for you and your company.\""
    ),
    36: (
        "\"Thank you.\"\n"
        "Leave slide up. Open the floor for Q&A."
    ),
}


def _apply_speaker_notes(prs: Presentation) -> None:
    """Write _SLIDE_NOTES into each slide's notes pane (Presenter View)."""
    for idx, text in _SLIDE_NOTES.items():
        if idx >= len(prs.slides):
            continue
        slide = prs.slides[idx]
        slide.notes_slide.notes_text_frame.text = text


# ── Entry point ───────────────────────────────────────────────────────────

def _build_one(output_path: str, flat: bool) -> None:
    """Build a single PPTX. flat=True swaps MP4 embeds for still images."""
    global _FLAT_MODE
    _FLAT_MODE = flat
    prs = (Presentation(TEMPLATE) if TEMPLATE else Presentation())
    clear_slides(prs)
    build(prs)
    _apply_speaker_notes(prs)
    prs.save(output_path)
    label = 'flat' if flat else 'video'
    print(f'Saved: {output_path}  ({len(prs.slides)} slides, {label})')


if __name__ == '__main__':
    # Two outputs from the same code path: the live deck (MP4 embeds) and a
    # still-image fallback for rooms where MP4 playback may fail.
    _build_one(OUTPUT,      flat=False)
    _build_one(OUTPUT_FLAT, flat=True)

    # Slide-by-slide summary of the live deck (the flat one mirrors it).
    prs = Presentation(OUTPUT)
    for i, slide in enumerate(prs.slides, 1):
        shapes_with_text = [
            s.text_frame.text.strip()[:50]
            for s in slide.shapes
            if s.has_text_frame and s.text_frame.text.strip()
        ]
        label = shapes_with_text[0] if shapes_with_text else '(no text)'
        enc = sys.stdout.encoding or 'utf-8'
        print(f'  Slide {i:2d}: {label.encode(enc, errors="replace").decode(enc)}')
