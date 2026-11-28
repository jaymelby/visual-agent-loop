# Playbook: Promoting a Polished UI Image to a Clickable HTML Prototype

Because this workflow generates UI mockups as **real HTML/CSS/SVG** (rather than flat diffusion PNGs), graduating from an approved visual mockup to a clickable executive prototype does **not** require starting over. You keep 100% of the `:root` design tokens, typography, layout geometry, and SVG visuals.

---

## Step-by-Step Repeatable Promotion Checklist

Follow these 5 exact steps (the same sequence verified on the Alder & Cove pilot) whenever a static UI render is polished enough to become an interactive prototype:

### Step 1 — Freeze the Approved Visual Baseline
1. Copy your approved static mockup so you always have a visual ground truth:
   ```powershell
   Copy-Item ui.html ui_static_baseline.html -Force
   ```
2. List the **3–6 target states** stakeholders need to experience (happy path, exception/modal, context switch).
3. Capture static state snapshots and review them side-by-side on the Figma-style storyboard (`canvas.html`):
   ```powershell
   foreach ($s in @("default","approved","escalate","next-client")) {
     .\.venv\Scripts\python.exe render_turn.py 1 ui.html --state $s --out-dir renders/states
   }
   .\.venv\Scripts\python.exe render_turn.py 1 canvas.html --width 1600 --height 1060 --dpr 2 --out-name storyboard_canvas.png
   ```

### Step 2 — Extract a Single Client-Side `APP_STATE` Model
Refactor hardcoded HTML text/numbers into a single JavaScript data model inside the same single-file `ui.html` (zero npm build step, zero bundler, zero server required):
- Keep **all CSS `:root` tokens and layout grid rules untouched**.
- Store entities (e.g., `CLIENTS`), active selections (`activeClientId`, `activeNav`, `chartRange`), live controls (`callMuted`, `callHeld`), and decision state (`pending` → `approved` | `escalated`) in `APP_STATE`.
- Preserve URL query-param hooks (`?state=default|approved|escalate|next-client`) so `render_turn.py` and `canvas.html` continue working for slide exports.

### Step 3 — Wire Progressive Zero-Build Interactivity
Add interactions in 4 clean layers inside `ui.html`:
1. **Primary Decision Loop:** Main CTA (`Approve & Release`), `Undo`, editable `Edit` modal, editable `Escalate` modal, and live toggle switches (`Send on approve`).
2. **Navigation & Workspace Context:** Clickable queue cards (all 4 clients), sidebar filters (`Active Desk`, `Wire & Treasury`, `Policy Playbooks` slide-over drawer), chart timeframe buttons (`3M / 12M / ALL`), and top-bar `Mute` / `Hold` voice controls.
3. **Inspection & Agentic Co-Pilot:** Clickable ledger rows opening a slide-over audit drawer, clickable Co-Pilot suggestion chips, and a live `<form>` prompt input appending responses inside a scrollable Co-Pilot area (remember `flex-shrink: 0` on cards inside scroll containers so cards never squish!).
4. **Power-User Polish:** `Ctrl+K` Command Palette with live search filtering, `Esc` + backdrop dismissal on all modals/drawers, and warm toast confirmations.

### Step 4 — Automate Click-Path & Layout Verification (`test_prototype.py`)
Never assume interactions didn't introduce console errors or layout overflow. Write/run a lightweight Playwright journey test:
```powershell
.\.venv\Scripts\python.exe test_prototype.py
```
Verify every click path asserts:
- Expected DOM/KPI/state mutations happened.
- `scrollWidth <= innerWidth` and `scrollHeight <= innerHeight` (zero overflow).
- `0` browser console errors or uncaught exceptions.
- Captures PNG snapshots (`renders/proto_checks/*.png`) of interactive overlays (drawers, Co-Pilot replies, alternate clients, `Ctrl+K`).

### Step 5 — Visual Inspection & Offline Plan B Check
1. Open the captured `renders/proto_checks/*.png` images and inspect every interactive overlay (in our pilot, this caught `.action-card` squishing when Co-Pilot replies were appended!).
2. Verify offline/corporate-proxy resilience:
   ```powershell
   .\.venv\Scripts\python.exe render_turn.py 1 ui.html --offline --out-name proto_offline_check.png --out-dir renders/proto_checks
   ```
3. Share `ui.html` (and `canvas.html` + `renders/states/`) directly—colleagues can double-click `ui.html` in Microsoft Edge with no installation.

---

## Starting From an Existing Static PNG / Screenshot?
If you start with a PowerPoint slide, Figma export, or diffusion image:
1. Save it as `reference.png`.
2. Run the **6-turn visual loop** (`AGENT_SPEC.md`) targeting `reference.png` until `renders/turn_06.png` matches or surpasses it in crisp HTML/CSS.
3. Run **Steps 1–5** above to turn it into a clickable prototype.
