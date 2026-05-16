# CS MANTECH 2026 Workshop Talk — Design Spec

**Date:** 2026-04-10
**Event:** CS MANTECH Workshop — From Data to Decisions: Mastering Analytics for Compound Semiconductor Manufacturing
**Venue:** Portland Marriott Downtown Waterfront, Salon E — Monday, May 18, 2026
**Slot:** 60 minutes (50 min content + 10 min Q&A)

---

## Thesis Statement

> **Gen AI is the next accelerator on a ramp the compound semiconductor industry has been climbing for 30 years — and porting a BI dashboard to a web app is the lowest-friction proof of that, right now.**

If the talk drifts, come back to this sentence. Every slide, every claim, every demo moment should serve it.

---

## Abstract *(~150 words — use for submissions, program copy, internal pitches)*

This talk presents one engineer's practical experience using generative AI to port a Spotfire-style BI dashboard to a Python-based web application — in a single session, with heavily commented, readable output. The core argument: Gen AI is the latest accelerator in a 30-year Industry 4.0 progression, not a break from it. MES automated data collection. SPC automated monitoring. BI tools automated reporting. Each step eliminated a bottleneck and raised the ceiling on what one engineer could accomplish. Gen AI automates the gap between "I have data" and "I know what to do about it." The engineers who learned the previous tools gained leverage; the work changed around those who didn't. Gen AI is that pattern again — with a larger capability jump and a lower barrier to entry. The talk includes a live demo, a reusable Claude prompt template (shareable QR code), and an honest framing of the current moment. No vendor pitch, no hype — one field report, one thing that works, one on-ramp.

---

## Title

**"AI: Slop or Taking Our Jobs?"**
**Subtitle:** "One Engineer's Honest Take, Porting Dashboards with Gen AI"

The subtitle was reinstated after initial talks — it clarifies the scope and signals a practical, credibility-first tone before the audience enters the room.

---

## Context & Fit

This talk sits within the *Data Analysis Techniques for CS Manufacturing* section of the day, alongside presentations on Spotfire (Brad Hopper) and Agentic AI (Abeer Singhal, Sentient), with a capstone from Databricks. The talk is positioned as a practical bridge between "here is a BI tool" and "here is the autonomous factory of the future" — grounding the day's larger themes in something the audience can immediately understand and act on.

The core thesis: **porting a BI dashboard to a web app with AI assistance is a concrete, low-barrier entry point into the broader Industry 4.0/5.0 transformation.** It is accessible to engineers who are not software developers, and it demonstrates AI as a productivity multiplier rather than a replacement.

---

## Audience

- Mixed: process engineers, data practitioners, managers, and some executives
- All have experience with BI tools (Spotfire, Minitab, JMP, etc.)
- Most do not have software engineering backgrounds
- Many work at companies with strict AI governance or legal clearance requirements
- This audience values precision and transparency — they will challenge hand-waving, approximations, and unsupported claims
- They respond to credibility first, inspiration second

---

## Learning Outcomes

By the end of this session, attendees will be able to:

1. Articulate why AI functions as a productivity multiplier for engineers rather than a replacement, using the Industry 4.0 tooling adoption parallel
2. Identify BI dashboards in their own work that are candidates for porting to a web application
3. Understand the workflow for using Claude to port a dashboard to a Python-based web app (Plotly Dash)
4. Evaluate the portability, extensibility, and transparency advantages of a web app vs. a BI dashboard
5. Recognize how this pattern connects to broader agentic and autonomous manufacturing trends
6. Understand what organizational steps (AI governance, policy review) may need to precede adoption

---

## Talk Structure

### Act 1 — Hook (5 min)

**Purpose:** Create shared acknowledgment of the tension the audience already feels.

Open with two direct questions to the room:
- "How many of you have read a headline saying AI is going to take your job?"
- "How many of you have tried an AI tool and thought — this is slop, this isn't ready?"

Acknowledge both reactions as legitimate. Do not dismiss them. Then reframe with a grounding statement that establishes the speaker's credibility and perspective:

> "I'm not here to tell you AI is magic, and I'm not here to sell you anything. This is one engineer's field report from the fab floor — here's what I actually found out."

Then the pivot:

> "I'm going to show you one specific thing AI does really well, and what that means for how we work."

**Format:** One or two slides, minimal text, no bullets. The questions and the field report framing do the work. "Field report" signals: this is practical experience, not theory, not vendor pitch.

---

### Act 2 — Automation Is the Job (10 min)

**Purpose:** Establish that Gen AI is not a disruption to Industry 4.0 — it is a continuation of it. Defuse replacement anxiety by grounding the conversation in a ramp the audience has already been climbing for 30 years.

**The reframe:** "We've been here before" implies a cycle — the same thing happening again. That's not quite right. The correct frame is a *ramp*: each step in the I4.0 progression automated the most expensive cognitive task of the step before it, and permanently raised the floor of what the next step started from.

- **MES** automated data collection — no more manual wafer journals
- **SPC** automated monitoring — no more watching charts by eye
- **BI tools** automated reporting — no more rebuilding the same spreadsheet every week
- **Gen AI** automates the gap between "I have data" and "I know what to do about it" — the analysis, synthesis, and "write the code to answer this question" step

Each tool raised the ceiling on what one engineer could accomplish. The engineers who learned the tools became more valuable, not less. Industry 4.0 was built on that compounding.

**The Gartner problem:** The standard hype cycle model predicts a Trough of Disillusionment followed by a Plateau of Productivity. For Gen AI, that plateau has not arrived — and may not arrive on the expected schedule. Each new capability wave (GPT-4, multimodal, reasoning models, agents) resets the clock before the previous wave settles. The floor after each wave is higher than the peak before the last one. This is not a bubble dynamic — it is a ratchet. The right graphic is not the Gartner S-curve; it is a staircase where each step is a capability wave and the baseline keeps rising.

**The "jobs" question:** Both framings in the discourse — "AI will take your jobs" and "AI is slop" — are wrong as stated. "Take your job" implies replacement (zero-sum). "Slop" implies no real capability. The correct framing is: specific *tasks* get automated, the engineer gets leverage. The engineer who adapts does more with the same hours. The one who doesn't finds the job description changing around them. That is exactly what happened with every previous rung on this ladder.

**The key sentence to close Act 2:**

> "The reason a web app is worth building today is not just that it works now — it's that it's the kind of asset that gets better with each new model. A Spotfire dashboard only moves when you push it."

Close with the pivot to the demo:

> "Today I want to show you the lowest-friction on-ramp into that amplification. Not a new platform to learn, not a rip-and-replace of your existing stack. Something you already have: your dashboards."

**Key constraint:** Do not frame BI tools as flawed or inadequate. Frame them as a foundation — the starting point of a journey, not a problem to solve.

**Visual:** xkcd 1319 (Automation) opens the act — engineers automate by reflex. This is what we do. Then the Industry 4.0 staircase: four ascending blocks (Collect/MES, Monitor/SPC, Analyze/BI, Decide/Gen AI) where the Gen AI step is highlighted in Qorvo blue. The hype cycle ratchet graphic (see slide 4) captures where we are on that arc.

---

### Act 3 — The Bridge (5 min)

**Purpose:** Explain why someone would port a dashboard — concisely and without overclaiming. Four honest reasons, with the fourth landing the strategic point that closes the loop with Act 2.

1. **Portability** — A web app is a URL. No client software, no file formats, no version mismatches. Works on any device, shareable with anyone.
2. **Extensibility** — A web app can connect to live data pipelines, trigger downstream actions, and integrate with other systems in ways a standalone BI tool cannot.
3. **Transparency** — The output is plain, readable Python. Every calculation, every chart, every filter is inspectable and modifiable. No black box.
4. **Future-proof** — A web app can call an AI model as part of its workflow. Today that means Claude generates the code. Tomorrow it means the app itself gets smarter as models improve — anomaly detection, root-cause suggestions, natural language queries. A Spotfire dashboard is a static artifact. A Python web app is a live software asset. When the next capability wave arrives, you update one function call.

The fourth point should land lightly — one sentence, not a sales pitch. It earns the strategic depth without making the talk feel speculative. The demo is still the proof of the first three; the fourth is the reason those three matter beyond this afternoon.

Licensing cost is acknowledged as a factor some organizations consider, but it is not presented as the primary driver. Let the audience draw their own conclusions about their specific context.

Key messages:
- **You are not throwing away your BI work. You are promoting it.**
- **A web app gets better with each new model. A BI dashboard only moves when you push it.**

---

### Act 4 — The Demo (20 min)

**Purpose:** Make the abstract concrete. Show the full workflow from existing dashboard to running web app.

**Demo format:** Pre-recorded video with narration. No live coding — too risky in a conference setting.

**The example:** A wafermap dashboard representative of CS manufacturing work — die-level yield map, Cpk summary, and basic SPC control charts. Familiar to the audience; immediately credible.

**Three-part structure:**

**Part 1 — The source (3 min)**
Show the starting point: the BI-tool-style wafermap dashboard. Walk through what it shows and why an engineer would use it. Establish that this is real, familiar work — not a toy example.

**Part 2 — The Claude interaction (7 min)**
Show the prompt used to describe the dashboard to Claude. Critically, the prompt includes an explicit instruction to comment the code heavily for a non-programmer audience — explaining not just *what* each section does but *why*. This is part of the demo, not an afterthought.

Show Claude generating the Plotly Dash code. Pause on the commented output. Let the audience read a few lines. The message:

> "This is plain Python. And Claude didn't just write it — it explained it. Every section tells you what it does and why. If you want to modify it, you have a guide. Unlike a closed platform, there is no black box here."

This reframes commenting from a cosmetic feature into a core part of the value: **AI doesn't just generate code, it generates code that teaches you what it built.**

Emphasize that the engineer is in control of the output — they can review, validate, and adjust every line, and the comments give them the vocabulary to do so even without a programming background.

**The shareable instruction set:**
A key deliverable of this talk is a reusable Claude instruction set (prompt template) that attendees can take home. This covers:
- How to describe a BI dashboard to Claude in a structured way
- The instruction to comment code heavily for non-programmers
- The instruction to explain every design decision inline
- Guidance on how to validate the output

This will be shared with attendees at the end of the talk (QR code / link). It is not just a demo artifact — it is the on-ramp for anyone in the room who wants to try this themselves. Display it briefly at the end of Part 2 so the audience knows it exists before the result reveal.

**Part 3 — The result (10 min)**
Show the Dash web app running. Interactive wafermap with die-level coloring and hover tooltips. Linked statistical plots. Filters. Compare side by side with the original dashboard. Walk through a few interactions to demonstrate fidelity.

Close the demo with a grounding statement: this was one dashboard, built in one session. Acknowledge that you do write code — and that you still found this faster with Claude. The implication for the audience is clear: if it accelerates someone who codes, consider what it enables for someone who doesn't.

---

### Act 5 — The Art of the Possible (10 min)

**Purpose:** Connect the demo to the larger trajectory without overclaiming or losing rigor.

Zoom out from the single dashboard. The demo was a proof of concept — one engineer, one afternoon, one web app. The pattern scales:

- A team that ports its dashboard library creates a shared, maintainable, version-controlled analytics layer
- Web apps that connect to live data pipelines update automatically — no manual export/import
- Apps that can call external systems begin to close the loop: from data, to insight, to action

This connects deliberately to the themes introduced earlier in the day — Abeer Singhal's agentic AI talk and the Databricks capstone following this session. This talk is not the end of the story. It is the entry point — the step where an engineer who has never written a web app can participate in the transformation.

**Call to action (last 2 min of Act 5):**

> "Some of you are ready to try this today. Others need to navigate your company's AI governance policy first — and that is the right call. Either way, knowing what's possible puts you in a better position to have that internal conversation from an informed perspective. Pick one dashboard. When the time is right, try it."

Do not pressure the audience. Acknowledge organizational constraints as legitimate. The goal is to leave them curious and equipped, not committed to a specific next step.

---

### Q&A (10 min)

Anticipated questions to prepare for:
- "How do you validate that the code Claude generates is correct?"
- "What happens when the data changes — does the app break?"
- "Our company doesn't allow cloud AI tools — is there an on-premise option?"
- "How does this compare to just using the BI tool's built-in Python integration?"
- "What's the skill floor for maintaining the output?"
- "Where can I get the prompt template you showed?"

---

## Demo Artifact Spec

**Source dashboard (to be built):** Spotfire-style layout with:
- Wafermap: die-level yield visualization, color-coded pass/fail, hover tooltip with die coordinates and measured value
- Cpk summary table: per-parameter process capability indices
- SPC control chart: X-bar or individual/moving range chart for a key parameter

**Ported output (to be built):** Plotly Dash web app with equivalent functionality:
- Interactive wafermap using Plotly `heatmap` or custom die layout
- Linked selection: clicking a die highlights the corresponding data point in the SPC chart
- Filter controls: lot, wafer, parameter
- Cpk calculated and displayed inline

**Technology stack:** Python 3.x, Plotly Dash, pandas. No external services required to run locally.

**Shareable instruction set (to be built):** A Claude prompt template attendees can use with their own dashboards. Includes:
- Structured format for describing a BI dashboard to Claude
- Instruction to generate heavily commented code with plain-English explanations per section
- Instruction to explain design decisions inline
- Shared via QR code / link at end of talk

---

## Tone & Delivery Principles

- **Credibility over enthusiasm.** This audience will disengage from hype. Every claim should be defensible.
- **Precision matters.** Do not hand-wave. If something is approximate, say so. If something has limitations, name them.
- **Respect the tools they use.** BI tools are not the villain of this story. They are the foundation.
- **Acknowledge constraints.** Legal, organizational, and technical constraints are real. Name them rather than pretending they don't exist.
- **The code is a feature, not a detail to hide.** Show it. Engineers who want to inspect it will trust the result more.

---

## Hype Cycle Analysis *(working notes — April 2026)*

This section captures the analysis behind the Act 2 hype cycle framing. Return here if the slide 4 graphic needs rethinking.

**Why the Gartner model doesn't fit Gen AI:**
The Gartner hype cycle assumes a single technology with a maturation arc: trigger → peak → trough → slope → plateau. Gen AI hasn't followed this pattern because:

1. **Capability keeps improving faster than adoption settles.** Each new wave (GPT-4, multimodal, Claude 3.5, o1 reasoning, agents) arrives before the previous wave's adoption and "slop" period resolves. The plateau never arrives because the clock keeps resetting.

2. **The floor never returned to zero.** Every "trough" after a Gen AI wave landed higher than the previous wave's peak. This is a ratchet, not a cycle.

3. **Both narratives (jobs + slop) have run in parallel since day one.** In a normal hype cycle, skepticism follows the peak. Here both the excitement and the criticism launched simultaneously in November 2022 and have run continuously — because both were simultaneously somewhat true and the stakes keep compounding.

**The "jobs" bind — and why it doesn't trap the talk:**
The two dominant framings in public discourse create an apparent trap:
- "AI will take your jobs" → scary, implies replacement is inevitable
- "The bubble will pop" → comforting, implies the threat goes away

Both framings assume a zero-sum dynamic. The talk's thesis escapes that bind: AI automates *tasks*, not jobs. The right historical parallel is MES, not the printing press. No engineer lost their job the day MES shipped. But the job description changed, and the people who adapted got leverage. Same pattern, new accelerator.

**Avoid:** "Bubble" language. Given the current economic context (April 2026), invoking bubbles opens a conversation about market valuation that is unresolvable in a workshop talk and undermines the practical thesis. The ratchet framing achieves the same analytical honesty without that loaded term.

**The closing sentence that earns the deeper point without restructuring the talk:**
> "The reason a web app is worth building today is not just that it works now — it's that it's the kind of asset that gets better with each new model. A Spotfire dashboard only moves when you push it."

This lands the "prepare for future waves" insight without turning the talk into an abstract strategy session. The demo remains the centerpiece.

---

## Decisions Log

*Key decisions made during development — updated each session so nothing is lost between conversations.*

| Date | Decision | Notes |
|------|----------|-------|
| 2026-04-10 | Spec created | Full structure agreed: 5-act talk, pre-recorded demo, Plotly Dash output |
| 2026-04-13 | Revised demo artifact approach | Build real workflow and test it: wafer generator → user builds Spotfire dashboard → iterate instruction set until one-shot → record demo |
| 2026-04-13 | "Silly image" wafermaps | Wafer pass/fail patterns encode recognizable images (smiley, Python logo, Claude logo, CSManTech logo) — more memorable, avoids IP concerns, signals synthetic data |
| 2026-04-13 | Die grid size: 21×21 | Increased from 15×15 to get recognizable logo detail in image-pattern wafermaps |
| 2026-04-13 | GitHub hosting for instruction set | Shared via QR code at end of talk; repo: csmantech-2026 |
| 2026-04-13 | Subtitle dropped | Title stands alone: "AI: Slop or Taking Our Jobs?" Framing handled in Act 1 ("one engineer's field report from the fab floor") |
| 2026-04-14 | Subtitle reinstated | "One Engineer's Honest Take, Porting Dashboards with Gen AI" — added to slides and spec |
| 2026-04-14 | Act 2 reframed | From "We've Been Here Before" (implies cycle) to "Automation Is the Job" (ramp/continuum). xkcd 1319 opens the act; I4.0 staircase visual carries the argument |
| 2026-04-14 | Slide 4 graphic: hype ratchet | Custom matplotlib graphic replaces Quote 1 text slide. Y-axis = Capability; Gartner plateau shown as dashed ceiling never reached; "You are here" at current wave. See `slides/generate_charts.py --mode ratchet` |
| 2026-04-14 | No "bubble" language | Avoid in all slides and narration — economically loaded right now, and the ratchet framing is more accurate anyway |
| 2026-04-14 | Closing sentence added | "The reason a web app is worth building today is not just that it works now — it's that it's the kind of asset that gets better with each new model. A Spotfire dashboard only moves when you push it." Earns the 'prepare for future waves' insight without restructuring the talk |

---

## Open Items

- [ ] Confirm talk slot position within the day's agenda
- [ ] Phase 1: Build wafer generator with image patterns → `data/wafer_data.csv`
- [ ] Phase 2: Build base PPTX slides from Qorvo template
- [ ] Phase 3: Draft instruction set v1
- [ ] Phase 4 (user): Build Spotfire dashboard from `wafer_data.csv` + save screenshots
- [ ] Phase 5–6: Validate and iterate instruction set until one-shot works
- [ ] Phase 7: Record demo video
- [ ] Phase 8: Finalize slides, GitHub release, QR code
- [ ] Prepare written Q&A answers for anticipated questions
- [ ] Verify company AI governance guidance for call-to-action caveat wording
- [ ] Confirm GitHub handle for repo URL on final slide
- [ ] Draft "why silly images" one-liner for audience questions

---

## Connections to Day's Agenda

| Session | Connection |
|---------|------------|
| Brad Hopper (Spotfire) | Source tool for the demo; framed as foundation, not competitor |
| Abeer Singhal (Sentient — Agentic AI) | This talk is the entry point; Abeer's talk is the destination |
| Kari Ross & Chandhana Padmanabhan (Databricks) | Capstone; this talk sets up the "art of the possible" theme they close with |
