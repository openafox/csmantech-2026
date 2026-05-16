# Prompt Template — Porting a BI Dashboard to Plotly Dash

This template gives Claude everything it needs to port a BI dashboard to a
self-contained Plotly Dash web application. Fill in the bracketed placeholders
for your dashboard, attach screenshots where indicated, and send the result to
Claude in a single message.

**See `example/prompt.txt` for this template filled in with the wafer yield
dashboard from the talk.** Reading the example first is the fastest way to
understand what "good" looks like for each section.

---

> **How to read this document**
>
> Blockquoted notes like this one are guidance. They explain what each section
> does, what to fill in, and common mistakes to avoid. They do not go in your
> prompt to Claude.
>
> Everything outside the blockquotes is prompt text. Copy it, fill in your
> details, attach your screenshots, and send.
>
> Your final prompt is the contents of each code-fenced block in this
> template, concatenated in order, with the fences removed.

---

## Section 1 — Review Before Building

> **Copy this section verbatim and place it at the very top of your prompt.**
>
> **Phased approach:** Claude's first response is clarifying questions only.
> After you answer them, Claude produces the plan in two parts (Design, then
> Plan), pausing for your confirmation after each. This catches wrong
> assumptions before any code is written, and chunking the output avoids
> mid-generation stalls from output token limits, which cause retry loops.
> Claude then delivers code one file at a time, waiting for confirmation
> between each. Once the app is running, Claude performs a self-review
> against design.md and plan.md and reports any deviations from the plan.

```
Treat this prompt as the complete source of truth. Work only from the text below and the files/screenshots it explicitly references.

Before writing any code or producing a plan, read this entire prompt carefully
AND open every file it references — use your Read tool on each screenshot
(they are images, inspect them visually) and on the sample data file (skim
columns, ranges, and a few rows). Your clarifying questions must be grounded
in what you actually saw in those files, not just the prose description. If
you ask a question that any of the referenced files already answers, you
skipped this step.

Think carefully before responding. Your FIRST response must be a numbered list
of clarifying questions — nothing else. Focus on anything that is ambiguous or
where a wrong assumption would require a rewrite. Especially look for gaps in:
  - Interactivity: selection granularity, cross-chart linking, hover contents,
    clear/deselect gestures
  - Business logic: formulas, edge cases, threshold values
  - Data: column types, any joins or transformations implied but not stated

After I answer your questions, think step by step through the full interaction
model and module boundaries. Deliver the plan in two parts, waiting for
confirmation after each part before continuing. After each part is confirmed
(with any corrections incorporated), write it to a markdown file in the app
directory:
  Part A → design.md
  Part B → plan.md

Part A, Design:
1. A brief summary of each component you will build
2. A complete list of all interactive behaviors you will implement
3. Known unknowns — questions you chose not to ask in the initial round
   but would have asked if given another round. State each as a question
   and note the interpretation you intend to use if it goes unanswered.
   This lets me pick off any that look load-bearing before you commit to
   them.
4. Any remaining assumptions (where you chose an interpretation and why)

  If you have corrections or changes, state them now. If my answers to
  your known-unknowns questions reveal further ambiguity, you may ask
  another round of questions before proceeding — that is cheaper than a
  rewrite. Incorporate the feedback and respond with only the revised
  items. Then write the confirmed part to design.md (using the Write
  tool) before proceeding to Part B. Do not start Part B until the file
  is on disk.

Part B, Plan:
5. Any information that is still missing
6. An implementation plan: list every file you will create, what it is
   responsible for, and the order you will build them in

  If you want to change the file list or build order, state it now.
  Incorporate the feedback and respond with only the revised items. Then
  write the confirmed part to plan.md (using the Write tool) before
  delivering any code files. Do not start file delivery until plan.md is
  on disk.

Wait for my confirmation of both parts. Then deliver one file at a time:
show the file contents, wait for my confirmation, write the file to disk, then
proceed to the next file.
```

---

## Section 2 — Standing Instructions

> **Copy this section verbatim. Modify only item 6 (data connection). Items 11,
> 12, and 13 are fixed — do not change them.**
>
> **Why one file at a time (item 12):** Large single-file outputs frequently
> cause the model to stall mid-generation due to output token limits — this is
> the most common reason a prompt like this appears to "hang" with no output.
> Delivering one file at a time keeps each response well within those limits
> and gives you a natural checkpoint to review each piece before building on it.
>
> These instructions govern how Claude writes and documents the output. They
> apply to any dashboard port.
>
> **Why the commenting requirements matter:** The goal is code you can read and
> verify even if you don't write Python day-to-day. "Explain the design
> decision, not just what it does" is the key instruction — it tells you *why*
> a section is structured the way it is, which is what you need when something
> needs to change later.
>
> **Why "prefer clarity over cleverness":** Without this, Claude writes compact
> code that is hard to follow and harder to modify. Simpler code is easier to
> audit and easier to hand off.
>
> **Why "do not add features":** Claude will add things you didn't ask for —
> export buttons, theme toggles, date pickers. These aren't always bad, but
> they add surface area to validate and can introduce subtle bugs. Add features
> in follow-up prompts after the core is confirmed working.
>
> **Why item 13 (defensive event handling) is here — added after this very
> dashboard's live demo session.** A cross-chart selection bug took eighteen
> back-and-forth iterations to diagnose because Plotly's `selectedData` event
> fires *two* different payload shapes for what is conceptually the same
> "selection cleared" gesture — `null` (user click outside markers) and
> `{"points": []}` (programmatic Patch of `layout.selections`). The handler
> caught only the first shape, so the second silently fell through to the
> "user really wants to clear" branch and wiped the just-set selection. The
> fix was eight lines; the diagnosis was the rest of the talk. Item 13 is
> the prompt-level guard so future ports don't repeat the experience —
> generalized beyond Plotly because the same trap exists in any
> event-driven framework (browser DOM events, WebSocket messages, REST
> error envelopes, etc.).

```
I need you to port a BI dashboard to a self-contained Plotly Dash web application.

Code quality requirements — follow these exactly:

1. Use Plotly Dash with dash-bootstrap-components for layout
2. Use pandas for all data handling
3. Comment every function with a docstring explaining what it does and why it
   is structured that way
4. Add an inline comment above every major code block (data loading, layout
   definition, each callback) explaining the design decision — not just what
   it does, but why it is done that way
5. If you make a choice between two reasonable approaches (e.g., a single
   multi-output callback vs. separate callbacks), note which you chose and
   why in a comment
6. Data connection: as described in the Data Source section below.
7. The app must run with `python app.py` after `pip install -r requirements.txt`
8. Dependencies come before code. Before writing any application file:
   (a) Ensure a Python virtual environment is active (check via
       `python -c "import sys; print(sys.prefix != sys.base_prefix)"` —
       if False, create one with `python -m venv .venv` and activate it
       using the command appropriate to the current shell).
   (b) Deliver requirements.txt pinning each package to the latest stable
       release on PyPI. Look up current versions via `pip index versions
       <package>` or https://pypi.org/pypi/<package>/json — do not guess
       from training memory, as these packages ship frequent bug fixes.
   (c) Run `pip install -r requirements.txt`.
   (d) Confirm the installed version of each key package before writing
       code against it (`python -c "import <pkg>; print(<pkg>.__version__)"`).
       If an installed version's API differs from what you recall, consult
       the package's current docs (WebFetch changelog or API reference)
       before writing code against the changed surface.
   Application files are written against the installed APIs, not guessed.
9. Prefer clarity over cleverness. If a simpler approach works, use it.
10. Build only what this prompt describes. When something is ambiguous, pick
    the simpler interpretation and record the assumption in a code comment.
11. Structure the app as multiple modules:
      server.py          — creates the Dash app instance, nothing else
      data.py            — data loading and all business logic calculations
      layout.py          — Dash layout definition, imports from components/
      callbacks.py       — all Dash callbacks, imports app from server.py
      components/        — one file per visual component
          __init__.py    — re-exports all components for clean imports
          [name].py      — one file per chart or table, named by component
      app.py             — entry point: imports layout and callbacks, runs server
    This structure avoids circular import issues: server.py is the only file
    that creates the app object; everything else imports from it.
    Keep each file under ~500 lines.
12. Deliver one file at a time: show the file contents, stop and wait for my
    confirmation, write the file to disk, then proceed to the next file.
13. Defensive event handling. Framework callbacks frequently fire multiple
    payload shapes for what is conceptually the same event — for example,
    Plotly's `selectedData` fires both `null` (user click outside markers)
    AND `{"points": []}` (programmatic clear via Patch on
    `layout.selections`); both mean "selection cleared." When you write an
    event handler:
    (a) Enumerate the payload shapes the event can take (null/missing,
        empty, populated, error states) and note which user gestures and
        which programmatic actions produce each.
    (b) Route same-meaning shapes through the same branch. Do not gate
        important logic on a single shape — `if payload is None` will miss
        the empty-collection variant and vice versa.
    (c) During initial development, print or log the raw payload at the
        entry of every event handler so the actual shapes are visible the
        first time you run the app. Confirm against your enumeration in
        (a). Remove the logging before final delivery.
    Without this, an unhandled shape will silently fall through to a
    branch that does the wrong thing — typically a bug that only surfaces
    during cross-component or cross-chart interaction and is expensive to
    diagnose after the fact.
```

---

## Section 3 — Dashboard Overview

> **Describe your source dashboard and attach screenshots.**
>
> Screenshots give Claude the layout, color scheme, proportions, and visual
> hierarchy — things that are tedious to describe in words. Text covers
> everything screenshots can't: interactivity, business logic, data structure.
> You need both.
>
> **Screenshots to take:**
> - Full dashboard, default state, no filters applied — the most important one
> - Full dashboard with a filter or selection active — shows what changes
> - Close-up of any chart with dense detail, small labels, or hover behavior
>   that matters
> - One screenshot per tab or view if the dashboard has multiple views
>
> **How to attach in Claude:**
> - claude.ai: click the paperclip icon before sending
> - Claude Code CLI (interactive): type `@path/to/screenshot.png` inline — this
>   auto-attaches the file
> - Claude Code CLI (prompt loaded from a `.txt` file): `@path` in file content
>   is just a literal string and does NOT auto-attach. Keep the `@path`
>   references as pointers and rely on the "open every file it references"
>   instruction in Section 1 — Claude must `Read` each path explicitly
> - API: include as `image` content blocks in the user message
>
> The placeholder lines below list the referenced files. Replace the paths
> with your actual files; leave them as `@path` references if you are sending
> the prompt as a loaded `.txt` file.

```
## Dashboard Overview

Source tool: [Spotfire / Power BI / Tableau / other]
Purpose: [one or two sentences — what does this dashboard do, and who uses it?]

Layout:
[Describe the overall structure in a few sentences: how many main components,
how they are arranged on the page, where the controls live. The screenshots
will fill in the visual detail.]

Reference material (open each of these with your Read tool before answering —
they are the only visual source of truth for layout, proportions, and visual
encoding):
  @path/to/full_dashboard_default.png
  @path/to/full_dashboard_with_selection.png
  @path/to/component_closeup.png
```

---

## Section 4 — Data Source

> **Describe what the dashboard reads from.**
>
> Include the connection type, the full schema of columns the dashboard uses
> (name, type, description, units), and rough dataset size.
>
> **Calculations and aggregates computed for display belong in Section 7
> (Business Logic), not here.** This section covers only what exists in the
> source — raw columns, not derived metrics.
>
> **For database connections:** describe the connection method (environment
> variable, config file, etc.) and the table or query that produces the working
> dataset. Claude will write the SQLAlchemy or database connector code based
> on what you specify here.
>
> **For CSV:** if your dashboard currently reads from a database but you want
> to start with a CSV export, note that here. The app can be built against the
> CSV first and reconnected to the database later.

```
## Data Source

Connection type: [CSV file / PostgreSQL / SQL Server / Oracle / Snowflake / other]

[If CSV:]
  File: [filename.csv]
  Path: [relative path from app.py, e.g., ../data/myfile.csv]

[If database:]
  Type: [PostgreSQL / SQL Server / Oracle / etc.]
  Connection: [how to connect — e.g., "SQLAlchemy; connection string in
               environment variable DB_URL"]
  Source: [table name, or paste the SQL query that produces the working dataset]

Schema — every column the dashboard uses:
  [column_name] ([type]): [description] [units if applicable]
  [column_name] ([type]): [description] [units if applicable]
  ... (one line per column)

Dataset size: [approximate row count and cardinality of key dimensions,
e.g., "~50,000 rows; 200 unique part numbers; data spans Jan–Dec 2025"]

Sample data: @path/to/sample_or_example_data.csv
(Open this with the Read tool before answering — confirm column types,
value ranges, and any quirks your schema description missed. For database
connections, attach a representative export of the query result.)
```

---

## Section 5 — Chart Inventory

> **List every chart, table, and visual component.**
>
> For each component, describe:
> - Chart type (scatter, bar, heatmap, data table, KPI card, etc.)
> - What data maps to what visual property (x-axis, y-axis, color, size, etc.)
> - Default state (what is shown when the app first loads)
> - Any special visual encoding: color thresholds, reference lines, conditional
>   formatting, annotations
> - For any continuous color scale, its normalization scope: per-panel (each
>   facet scales independently), per-row or per-column of a trellis, per-group
>   (e.g., per lot or per parameter), or global (one scale shared across the
>   whole filtered dataset). This determines whether values are visually
>   comparable between panels.
> - Whether this chart respects the Section 6 filter controls. Some dashboards
>   keep certain charts (e.g., an overview or yield summary) always at full
>   scope regardless of filters — call out exceptions explicitly.
>
> **Color rules and thresholds are business logic, not aesthetics.** If a cell
> turns red when a value drops below 1.0, say so here with the exact threshold.
> Claude will get it wrong if you leave it out.
>
> **For positional grids (wafer maps, die maps, spatial heatmaps):** specify
> Y-axis orientation explicitly. Plotly defaults to Y increasing upward, which
> flips the physical layout. If row 1 should appear at the top, say so — Claude
> will not infer it.
>
> For tables: list every column, including any that are conditionally formatted.

```
## Chart Inventory

### 1. [Component name]
Type: [chart type]
X-axis: [what column / what it represents]
Y-axis: [what column / what it represents]
Color / encoding: [how color or other visual properties are used]
Default state: [what is shown on first load]
Special encoding: [reference lines, thresholds, conditional formatting, etc.]

### 2. [Component name]
[repeat the same structure]

[Add one entry per visual component in your dashboard]
```

---

## Section 6 — Interactivity Inventory

> **List every interactive behavior. This is the section most often
> underspecified — and the most common cause of a dashboard that looks right
> but behaves wrong.**
>
> Screenshots cannot capture interactivity. It must be described in text.
>
> **For each filter control:**
> - Type (dropdown, multi-select, date range picker, slider, radio, etc.)
> - Where its options come from (unique values from a column, hard-coded list, etc.)
> - Exactly which components update when it changes
> - Default value on first load. For multi-selects over large option lists,
>   think twice before defaulting to "all selected" — it may cause a slow
>   initial render. State the default deliberately.
> - Cascading effects: does selecting in control A change the available options
>   in control B?
> - Empty-selection behavior (multi-selects only): what should the app show if
>   the user clears the control to zero selections — nothing, everything, or
>   re-populate with the default?
> - Select-All convenience (multi-selects with more than ~5 options): say
>   whether a "Select All" button is desired (default: no).
>
> **Multi-select × trellised charts:** If a multi-select control drives a chart
> that is trellised/faceted by that control's dimension, explicitly specify the
> layout when multiple values are selected — single row of panels, single
> column of panels, or 2-D grid indexed by (control-value, another-dimension).
> Without this, Claude will pick a layout that may not match the source.
>
> **For each chart interaction, answer all four questions:**
> 1. **Hover tooltip:** What fields appear, in what format?
> 2. **Selection granularity:** Is selection at the individual data-point level
>    (a single row, a specific die, a specific timestamp) or at the group/category
>    level (all rows for a part number, all die in a wafer)?
>    *This is the most commonly underspecified detail.* Get it wrong and the
>    cross-chart linking will be wrong in a way that is hard to fix later.
>    Example of record-level: "selecting outlier points in the box plot highlights
>    those exact die positions (by row/col) in the wafer map."
>    Example of group-level: "selecting a box highlights all die for that wafer."
> 3. **What updates on selection:** Name every chart, table, or label that
>    responds, and describe exactly what changes (color, filter, gray-out, etc.)
> 4. **Bidirectional linking:** If selecting in chart A drives chart B, does
>    selecting in chart B also drive chart A? Describe both directions explicitly.
>    If a link is one-way, say so. Also name the exact tuple of columns that
>    identifies one selectable unit across both charts — this is the join key
>    that makes cross-chart linking consistent (e.g., `(lot_id, wafer_id,
>    die_row, die_col)` for wafer die, `(timestamp, sensor_id)` for a time
>    series).
>
> **Clear/deselect:** Describe the gesture that clears a selection (double-click,
> clicking empty space, a reset button). If there is no clear gesture, say so.
>
> "No click behavior" and "one-way only" are useful answers — say them explicitly
> so Claude does not invent behavior.

```
## Interactivity

### [Control name]
  Type: [dropdown / multi-select / date picker / slider / radio / button / etc.]
  Options: [unique values from column X / hard-coded list: ["A", "B", "C"] / etc.]
  On change: [exactly which components update and how]
  Default: [value selected on first load]
  Cascades from: [name any control whose selection changes this control's options]

### [Control name]
  [repeat for each control]

### Chart interactions

#### [Chart name]
  Hover tooltip: [list every field that appears in the tooltip and its format]
  Selection granularity: [record-level (individual data point) / group-level
    (all records sharing a category value) — describe exactly what one "selection
    unit" is in terms of the underlying data columns]
  On select: [which other charts/tables respond, and what changes — color,
    gray-out, filter, label update, etc.]
  Reverse link: [if another chart can drive this one, describe what triggers it
    and what changes here — or state "none" if this chart is output-only]
  Clear gesture: [how the user deselects — double-click, click empty space,
    reset button — or "none"]

#### [Chart name]
  [repeat for each chart that has click or selection behavior]

  [For charts with no click/selection, write: "Hover only — no selection behavior."]
```

---

## Section 7 — Business Logic

> **Describe every calculation, aggregate, threshold, and rule not stored
> directly in the source data.**
>
> If you leave this section incomplete, Claude will guess — and it will guess
> wrong on exactly the things that matter most (formula details, threshold
> values, edge case handling).
>
> Include:
> - Any metric computed for display (formula, inputs, scope — e.g., "per wafer"
>   vs. "across the whole dataset")
> - Display format for every numeric metric: percentage vs fraction (0–100 vs
>   0–1), decimal places, units, thousands separator. "Yield" could mean 0.83
>   or 83.0% depending on convention.
> - If you use the word "outliers" anywhere, state the definition: Tukey
>   (outside [Q1 − 1.5·IQR, Q3 + 1.5·IQR]), spec-limit based (outside [LSL,
>   USL]), Z-score threshold, or other. The default Plotly box plot uses
>   Tukey; Claude assumes that unless told otherwise.
> - Color rules with exact thresholds and what they mean
> - Status or pass/fail rules — especially the boundary conditions
> - How the app should handle edge cases: missing data, null values, division
>   by zero, values outside expected ranges
>
> **Tip:** If you have a formula documented somewhere (a spec sheet, a wiki
> page, a comment in the existing code), paste it here verbatim. Precision
> matters more than brevity in this section.

```
## Business Logic

### [Metric or rule name]
[Describe the calculation precisely. Include the formula, the inputs it uses,
the scope (per row? per group? across the whole filtered dataset?), and the
units of the result.]

### [Color rule or threshold]
[Name the threshold values and what color or state they map to. E.g.:
  value >= 1.33  → green
  1.0 <= value < 1.33 → yellow
  value < 1.0   → red]

### [Pass/fail or status rule]
[Describe the exact condition. Note whether a record fails if ANY condition
is true or only if ALL conditions are true.]

### Edge cases
[Describe how the app should handle: missing values, null columns, empty
filtered results, division by zero in calculated fields, values outside
the expected range.]
```

---

## Section 8 — Output Requirements

> **Copy this section and fill in the title and data connection line.**
>
> The delivery order should match the implementation plan from Section 1.
> Replace the component file names with the actual names from your chart
> inventory once you know them, or leave them for Claude to fill in from
> the plan.
>
> Keep the final two instructions as written.

```
## Output Requirements

App directory: [path/to/app/ relative to repository root]. Create all files
inside this directory. All paths below are relative to it.

Deliver the files from your implementation plan one at a time. For each file:
show the contents, wait for my confirmation, write the file to disk, then
proceed to the next. Suggested order:
  requirements.txt          deliver FIRST; install before writing any other file
  server.py
  data.py                   think carefully: data shapes, business logic, edge cases
  components/__init__.py
  components/[name].py      for components with selection or conditional rendering:
                              think carefully through the full display logic first
  layout.py
  callbacks.py              think carefully: full callback graph, cross-chart linking,
                              selection state management
  app.py

The app runs with:
  pip install -r requirements.txt
  python app.py

Default port: 8050
Browser tab title: "[Your Dashboard Title]"
Visible page heading: "[Your Dashboard Title]"
Data connection: [matches what you specified in Section 2]

Include only the features described in this prompt. Omit authentication
unless specified above.

After all files are written, run `python app.py` (dependencies were
installed in step 8 before any code was written). Confirm the server
starts without error and report the URL where the app is listening.
If startup fails, show the error, propose a fix, wait for my
confirmation, then apply it.

Once the app is running, perform a self-review against the design. Walk
through design.md and plan.md item by item, and produce a two-column
report: "Built as planned" vs "Deviated because X". Every component,
behavior, and assumption goes in exactly one column. If the "Deviated"
column is empty, say so explicitly. List anything that cannot be
verified without interacting with the UI under "Deviated" with reason
"requires manual UI verification" rather than claiming success. Write
the report to review.md in the app directory (using the Write tool)
before considering the task complete.
```
