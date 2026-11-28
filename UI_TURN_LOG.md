# Alder & Cove Private Client Desk — UI Visual Loop & Prototype Log

This log records how the visual render-inspect-correct loop produced the warm light-mode enterprise UI (`ui.html`), its 4-state Figma-style storyboard (`canvas.html`), and the full clickable single-file HTML prototype—verified at `1440×900 @ 2× DPR` (`2880×1800px`) in headless Microsoft Edge.

---

## Phase A — 6-Turn Static UI Visual Loop

### Turn 1 — Shell Layout, Warm Daylight Tokens & Typography
![UI Turn 01](renders/turn_01.png)
- **Built:** 3-zone enterprise grid (`256px` queue rail, `flex` Client 360° canvas, `416px` Agentic Co-Pilot pane), warm alabaster/linen palette (`#F6F4EE`), deep spruce brand anchor (`#1B4D3E`), and CDN Google Fonts (`Instrument Serif`, `Plus Jakarta Sans`, `JetBrains Mono`) with system fallbacks.
- **Visual Review:** Clean proportions and zero layout overflow; left rail had empty bottom space and center/right panels were placeholders.

### Turn 2 — Realistic Wealth Data, Inline SVG Chart & Ledger
![UI Turn 02](renders/turn_02.png)
- **Upgraded:** Populated Elena Vance's Client 360° hero, 3 KPI cards, 12-month inline SVG liquidity reserve chart with amber post-wire projection, 5-row transactions ledger featuring the flagged `$42,500` Lisbon escrow wire, and the humane *Afternoon Rhythm* sidebar widget.
- **Visual Review & Bugs Caught:**
  1. The 5th ledger row (`Notário Silva & Associados`) was clipped in half at the bottom of the card.
  2. Client hero metadata wrapped awkwardly onto 2 lines.
  3. The middle KPI title (`LIQUID CASH & TREASURY`) wrapped onto 2 lines, dropping `$318,450` below the other two KPI baselines.

### Turn 3 — Agentic Co-Pilot Orchestration Panel + Layout Fixes
![UI Turn 03](renders/turn_03.png)
- **Upgraded:** Fixed hero single-line wrapping, KPI baseline alignment, and ledger clipping; built the full **Alder Co-Pilot** panel (live call transcript & extracted intent, 4-step autonomous verification trace, elevated Human-in-the-Loop *Approve & Release* card with policy citation & risk score, auto-drafted confirmation with toggle, and bottom prompt bar).
- **Visual Review & Bugs Caught:** ~70px vertical dead space above the Co-Pilot input and ~100px gap above *Afternoon Rhythm*; chart needed a `Settled` / `Post-Wire` legend + `Post: $275.9k` label; `1.4S TOTAL` inherited uppercase casing.

### Turn 4 — Vertical Rhythm, Density & Chart Clarity
![UI Turn 04](renders/turn_04.png)
- **Upgraded:** Added a 4th scheduled client (`Camille Laurent`) to balance the queue rail, added a compact ledger footer strip, added chart legend + `Post: $275.9k` callout, fixed `1.4s total` casing, and added Quick Co-Pilot suggestion chips above the prompt bar.
- **Visual Review & Bugs Caught:** `Active Desk` badge still read `3` instead of `4` (data consistency catch); `Post: $275.9k` sat close to `Target Reserve Floor ($150k)`; prompt chips wrapped 2+1.

### Turn 5 — Humanized Warmth & Tactile Craft
![UI Turn 05](renders/turn_05.png)
- **Upgraded:** Added bespoke Alder & Cove botanical leaf-and-wave SVG emblem, live voice waveform + Mute/Hold controls in the top call capsule, `Lisbon 7:18 PM · 66°F` sunlit client context chip, rounded transaction category icons, balanced 2×2 prompt chips, fixed `4` queue count, and added status bar break iconography.
- **Visual Review & Bugs Caught:** Moving `Target Reserve Floor ($150k)` to the far left kissed the start of the `Dec` curve; added minor tactile polish for Turn 6.

### Turn 6 — Final Executive Polish & Offline Plan B Verification
![UI Turn 06](renders/turn_06.png)
- **Upgraded:** Positioned `Target Reserve Floor ($150k)` cleanly in the open mid-chart space, added live green dot to active queue card, subtle top highlight on primary button, and verified `--offline` mode ([turn_06_offline.png](renders/turn_06_offline.png)) renders with `0` layout overflows on native Windows system fonts.

---

## Phase B — Multi-State Storyboard Canvas (`canvas.html`)
![Storyboard Canvas](renders/storyboard_canvas.png)
- Added `?state=default|approved|escalate|next-client` query support to `ui.html` and `--state` to `render_turn.py`, rendered all 4 states into `renders/states/`, and built a Figma-style pan/zoom interactive flow board (`canvas.html`).
- **Visual Review & Bugs Caught:** First render caught a metadata overlap on `state_next-client.png` (`•••• 9104` touching the preference note), a 2-line legend wrap on `state_approved.png`, vertical flow arrows slightly touching row-1 captions on `canvas.html`, and an empty lightbox `<img src="">` diagnostic—all fixed and re-verified clean (`0` issues).

---

## Phase C — Full Clickable HTML Prototype & Playwright Click-Path Audit
- Promoted `ui.html` to a clean `APP_STATE`-driven zero-build prototype (archiving `ui_static_baseline.html`) with all 4 queue clients, dynamic `3M / 12M / ALL` SVG charts, clickable ledger audit drawer, `Ctrl+K` command palette, `Mute`/`Hold` toggles, editable Proposal & Escalation modals, working `Send on approve` toggle, and live Co-Pilot chat/chips.
- **Automated + Visual Verification (`test_prototype.py`):** All 9 click journeys passed with `0` console errors and `0` page overflows. Visual inspection of the Co-Pilot chat capture caught `.action-card` squishing vertically inside `.copilot-scroll` when live replies appended—fixed cleanly with `.copilot-scroll > * { flex-shrink: 0; }` and re-verified.
