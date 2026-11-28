# Visual Render-Inspect-Correct UI Loop Specification

## Purpose
A reusable, portable workflow for generating **production-grade, pixel-crisp application UI mockups** as single-file HTML/CSS/SVG documents rendered via headless Microsoft Edge (`render_turn.py`). Unlike diffusion models, this approach guarantees legible typography, accurate financial/domain data, exact layout alignment, and surgical iterative control.

---

## Current Pilot Objective
Build a crisp, realistic, **human-warm light-mode enterprise UI** in `ui.html`:
> **Alder & Cove Private Wealth — Agentically Enabled Service Representative Workspace**
> A modern, refreshing, non-dystopian desktop application for a financial services rep handling a live high-touch client interaction, augmented by a transparent, human-in-the-loop AI Co-Pilot.

### Visual Direction (Anti-Dystopian Enterprise)
- **Atmosphere:** Warm, calm, daylight-inspired hospitality meets modern fintech precision (inspired by Mercury, Linear, Ramp, and tactile editorial stationery—never cold cubicle gray).
- **Palette:** Warm alabaster/linen canvas (`#F6F4EF`), crisp elevated white cards (`#FFFFFF`), soft warm-stone borders (`#E6E2D8`), deep spruce green brand anchor (`#1B4D3E`), warm amber/terracotta highlights (`#C87A2B`), calm sage success tones (`#2E7D5B`), and a gentle indigo/plum-tinted AI Co-Pilot surface so human data and agentic suggestions are visually distinct at a glance.
- **Typography:** CDN-enhanced Google Fonts (`Plus Jakarta Sans`, `Instrument Serif` for restrained editorial accents, `JetBrains Mono` for tabular account/audit codes) paired with a carefully tuned system fallback stack (`'Segoe UI Variable', 'Segoe UI', system-ui, sans-serif`) so layout metrics stay rock-solid offline.
- **Realism & Legibility:** Aligned tabular numerals (`font-variant-numeric: tabular-nums`), realistic masked account numbers, crisp inline SVG icons and charts, authentic financial workflows, and humane micro-copy.

---

## Technical Constraints & Work-Laptop Portability
1. **Single-File Architecture:** Keep each UI self-contained in a single HTML file (`ui.html`) with CSS custom properties (`:root` design tokens) so brand colors, density, or states can be swapped in seconds.
2. **CDN-First with Guaranteed Offline Plan B:**
   - Allowed CDNs: Google Fonts, jsDelivr, unpkg (JS/CSS libraries). Never rely on AI model hubs or file-sharing hosts.
   - **Graceful Degradation:** All icons, charts, avatars, and layout geometry must be pure CSS + inline SVG (zero broken images or missing icon squares if CDNs are unreachable).
   - **Offline Verification:** Run `render_turn.py ... --offline` at the end of a build to verify that Plan B (system fonts, zero network) looks clean and has zero layout overflow.
3. **Viewport & Sharpness:** Design for a crisp `1440×900` desktop canvas captured at `2×` DPR (`2880×1800px` PNG) with **zero horizontal or vertical page overflow** unless `--full-page` is intentionally used.
4. **Readiness Signal:** Set `window.__SCENE_READY__ = true;` once fonts/DOM/SVG rendering has settled.

---

## The Visual Render-Inspect-Correct Loop Protocol
Execute **6 sequential iterations** (adjustable for future projects). For **every turn `N` from 1 to 6**, follow this 4-step sequence:

1. **Edit `ui.html`:** Build or refine the UI layout, data, visual hierarchy, and craft.
2. **Render & Audit via Terminal:** Run:
   ```powershell
   .\.venv\Scripts\python.exe render_turn.py <N> ui.html
   ```
   *(Optional flags: `--width 1440 --height 900 --dpr 2 --offline --crop "#copilot:copilot"`)*
3. **Visual & Programmatic Inspection (Crucial):**
   - Open `renders/turn_<NN>.png` using the image-reading tool and inspect typography, spacing, contrast, alignment, and realism.
   - Check terminal output for `FONTS_LOADED`, `LAYOUT_DIAGNOSTICS`, and `CONSOLE_DIAGNOSTICS`.
4. **Structured Critique & Plan:** Log a concise 3-bullet critique:
   - **What I See:** Honest visual assessment of hierarchy, density, warmth, readability, and polish.
   - **Flaws to Fix:** Specific spacing, alignment, contrast, overflow, or realism defects.
   - **Next Turn Upgrade:** Concrete changes for turn `N+1`.

### 6-Turn UI Pacing Rubric
- **Turn 1 (Architecture, Tokens & Warm Shell):** 1440×900 3-zone grid (top header + live call strip, left queue/nav rail, center Client 360° workspace, right Agentic Co-Pilot pane) with warm linen palette, typography tokens, and clean structural proportions.
- **Turn 2 (Realistic Financial Content & Inline SVG Charts):** Populate authentic wealth-management data (client header, personal context chip, account balances with tabular numerals, 12-month liquidity/cashflow SVG chart with axes & callout, recent transactions ledger featuring a flagged international wire hold).
- **Turn 3 (Agentic Co-Pilot & Human-in-the-Loop UX):** Build live transcript intent capture, compact autonomous tool-call verification trace (AML/OFAC, policy check, voice biometrics, beneficiary history), an interactive-looking **Approve & Release Wire Hold** action card with policy citation + confidence/risk indicator, and an auto-drafted client follow-up message.
- **Turn 4 (Layout Audit, Spacing Rhythm & Density Balance):** Resolve every `LAYOUT_DIAGNOSTICS` warning, refine padding/margins, eliminate cramped text or dead space, and tighten visual hierarchy so the active decision jumps out cleanly.
- **Turn 5 (Warmth, Craft & Humanizing Micro-Details):** Add bespoke SVG brand mark, warm editorial avatars, live audio waveform pill, refined borders/elevation shadows, humane shift/queue status bar, subtle card accents, and crisp iconography.
- **Turn 6 (Executive Polish & Offline Plan B Verification):** Final pixel-level polish on contrast, alignment, and micro-copy, followed by a `--offline` verification render (`turn_06_offline.png`) to confirm full corporate-laptop portability.
