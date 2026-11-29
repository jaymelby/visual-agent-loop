# Venice Rainy Night Canal — 16-Turn Visual Render-Inspect-Correct Log

This log documents the full 16-turn stress test of the visual render-inspect-correct loop on a single-file Three.js (`r170`) WebGL2 scene (`scene.html`), rendered via headless Microsoft Edge (`render_scene.py`, `1280×720`, Intel Arc D3D11).

Every turn followed the exact cycle: **Edit `scene.html` → Render PNG + Console Audit → Visually Inspect PNG → Fix Defects & Upgrade.**

---

## Summary of Key Visual Bugs Caught Only by Inspecting Renders
- **Turn 1:** Analytical water reflection summed across 8 lanterns blew out into a blinding silver-white sheet.
- **Turn 3:** Quadratic Bézier bridge deck midpoint (`y = 4.20`) dipped below the semicircular arch vault (`y = 4.50`), slicing through the stone crown, while gondola bow lights clipped into nearby *paline* mooring poles.
- **Turn 7:** Volumetric light cones using `MeshBasicMaterial` showed hard geometric triangle edges.
- **Turn 11:** Applying a cubic S-curve (`col * col * (3 - 2*col)`) to unclamped HDR `UnrealBloomPass` output (`r > 1.5`) drove Red negative, turning bright lantern cores neon green.
- **Turn 14:** Isolated a stray bright blue-white streak right of the foreground gondola stern to a grazing `moonLight` specular reflection off the curved `DoubleSide` hull underside captured inside Pass 1 (`reflRT`), and caught that stroked 2D splash icons read slightly cartoon-like.

---

## Turn-by-Turn Progression

### Turn 1 — Canal Foundation, Facades, Bridge & Water Shader v1
![Turn 01](renders/scene_turn_01.png)
- **Built:** Low canal perspective camera, stormy night sky dome, wet stone walkways, procedural weathered brick/plaster facades with lit windows, segmented arch bridge, distant campanile, 8 sodium-vapor wall lanterns, custom GLSL water shader, and `UnrealBloomPass`.
- **Visual Review & Flaws Caught:** Water shader specular sum blew out the entire canal into a bright milky-silver sheet; bridge arch lacked solid masonry spandrels and continuous handrails; distant campanile vanished into the dark sky; lit windows were flat blown-out yellow rectangles.

### Turn 2 — Dark Reflective Water v2, Extruded Bridge, Gondolas, *Paline* & Rain
![Turn 02](renders/scene_turn_02.png)
- **Upgraded:** Rebuilt water shader with deep obsidian-teal base, raindrop splash rings, and narrow golden lantern glints; replaced bridge with extruded solid stone arch + curved balustrade + crown streetlamp; added warm curtain-textured windows, wrought-iron Juliet balconies, striped Venetian *paline* poles, 2 curved black-lacquered moored gondolas, and 1,900 slanted rain streaks.
- **Visual Review & Flaws Caught:** Overall night exposure was slightly dark; the foreground gondola faced away from the camera hiding its brass *ferro*; rain streaks read too uniform/bright blue over the campanile; the campanile spire top was cropped off at the top frame edge.

### Turn 3 — Composition, Gondola Bow *Feral* & Campanile Framing
![Turn 03](renders/scene_turn_03.png)
- **Upgraded:** Lifted exposure (`1.32`), turned both gondolas toward the camera and added warm Venetian bow *feral* lanterns, boosted vertical golden water ribbons, focused rain brightness inside lantern halos, and lowered the campanile so its full pyramidal spire + golden finial sat cleanly inside the frame.
- **Visual Review & Flaws Caught:** Both gondolas' bow *feral* lights sat centimeters from the striped *paline*, blasting them into huge neon-orange bloom squares; the bridge's quadratic Bézier crown (`controlY = 5.55` → midpoint `4.20`) dipped below the arch radius (`4.50`), leaving a thin broken bridge arch.

### Turn 4 — Bridge Crown Math Fix & Clean Mooring Spacing
![Turn 04](renders/scene_turn_04.png)
- **Upgraded:** Raised bridge crown Bézier control point (`5.55 → 7.60`, solid crown `y = 5.225` over `4.35` arch vault), toned bow *feral* intensity (`7.5 → 1.8`), shifted conflicting *paline* clear of the prows, and tightened bloom threshold (`0.58 → 0.66`).
- **Visual Review & Flaws Caught:** Clean solid Venetian arch bridge and zero pole bloom—established our baseline before pushing for photographic realism.

### Turn 5 — True HDR Planar Mirror Water Reflections
![Turn 05](renders/scene_turn_05.png)
- **Upgraded:** Added a mirrored `reflCamera` rendering into a `1024×1024` `HalfFloatType` `WebGLRenderTarget` with a water clipping plane, sampled inside the water GLSL shader with ripple-distorted projective UVs.
- **Visual Review & Flaws Caught:** Single largest leap toward realism—palazzi, glowing windows, *paline*, and golden reflections now shimmer upside-down in the canal. Spotted a tiny blue-white artifact right off the foreground gondola stern and noted boxy rectangular facades.

### Turn 6 — Venetian Gothic *Piano Nobile* Arches, Quoins & Chimneys
![Turn 06](renders/scene_turn_06.png)
- **Upgraded:** Replaced upper rectangular windows with carved semicircular Venetian arch hoods, fanlight glass, limestone stringcourses, alternating corner quoins, arched *porte d'acqua* doorways, terracotta roof eaves, and flared Venetian funnel chimneys (*camini*); clamped planar reflection HDR values and separated the rear-right gondola from its *palina*.
- **Visual Review & Flaws Caught:** Unmistakable Venetian architectural silhouette; caught overly glossy specular bloom spots on `limestoneMat` (`clearcoat: 0.35`) right beside the foreground streetlamps, and noted dark shadow-crushed walkways.

### Turn 7 — Volumetric Rain-Mist Halos, Wet Puddles & Stone Canal Steps (*Rive*)
![Turn 07](renders/scene_turn_07.png)
- **Upgraded:** Added additive radial mist halo sprites + downward light-cone veils under every streetlamp, glistening warm walkway puddles, carved 4-tier wet stone canal steps (*rive*) descending into the water, and matte-damp limestone roughness (`0.74`).
- **Visual Review & Flaws Caught:** Stone steps and puddle glows added huge foreground depth and eliminated limestone hotspots, but the `MeshBasicMaterial` light cones exhibited hard geometric triangle edges.

### Turn 8 — Fresnel Volumetric Mist Shaders, Hero Gondola & Mooring Ropes
![Turn 08](renders/scene_turn_08.png)
- **Upgraded:** Replaced flat cones with custom Fresnel + vertical-fade volumetric `ShaderMaterial` mist cones; upgraded hero gondolas with extruded S-curve Venetian *ferro* blades + 6 *sestieri* teeth, tufted crimson velvet benches with bolsters & gold trim, twin brass *cavallini*, wooden oars (*remi*), and sagging catenary mooring ropes tied to the *paline*.
- **Visual Review & Flaws Caught:** Zero hard spotlight edges and rich gondola craftsmanship; looking through the bridge arch still revealed a dark empty void, and the bridge face lacked carved voussoir detail.

### Turn 9 — Carved Bridge Voussoirs & Distant Canal Palazzo
![Turn 09](renders/scene_turn_09.png)
- **Upgraded:** Added 19 Istrian limestone arch voussoirs + projecting keystone on the bridge face, warm under-arch bounce lighting, and a distant angled palazzo with warm glowing windows + misty streetlamp visible through the arch; nudged the bow *feral* forward toward the *ferro*.
- **Visual Review & Flaws Caught:** Bridge voussoirs reflected beautifully in the water, but wide gaps between blocks read slightly dashed, and the distant palazzo's tall flat roofline (`13.5m`) cut horizontally across the lower campanile.

### Turn 10 — Interlocking Arch Ring, Stormy fBM Clouds, Low Mist & Bokeh Rain
![Turn 10](renders/scene_turn_10.png)
- **Upgraded:** Interlocked 21 alternating pale/warm stone voussoirs into a continuous masonry arch ring, lowered and pitch-roofed the distant palazzo beneath the campanile, added 3 layered floating canal mist sprites, upgraded sky clouds to 4-octave fBM, and added 24 foreground out-of-focus bokeh raindrop glints.
- **Visual Review & Flaws Caught:** Strong atmospheric depth and architectural readability; darkest foreground shadows crushed slightly toward flat black with faint smooth gradient banding in mist.

### Turn 11 — CineStill 800T Film Grading & Grain *(HDR Bug Caught!)*
![Turn 11](renders/scene_turn_11.png)
- **Upgraded:** Upgraded final post-processing pass to split-tone teal-indigo shadow lift, creamy warm highlights, subtle film S-curve, and ISO-1600 organic grain, plus a soft foreground sky fill.
- **Visual Review & Flaws Caught:** Visual inspection immediately caught neon-green cores on bright lanterns and the gondola stern—the cubic S-curve `col * col * (3 - 2*col)` inverted Red wherever unclamped HDR bloom exceeded `1.5`.

### Turn 12 — Safe HDR Rolloff & Reflection Vibrancy Balance
![Turn 12](renders/scene_turn_12.png)
- **Upgraded:** Added HDR shoulder rolloff and `[0..1]` clamp *before* the S-curve, lifted exposure (`1.44`) and planar water reflection mix (`1.15x`), and excluded foreground bokeh sprites from Pass 1 (`reflRT`).
- **Visual Review & Flaws Caught:** Neon-green artifacts completely gone—rich indigo night sky reflections, golden arched windows, and velvety mist; foreground gondola *ferro* remained slightly dark in profile and rain streaks could read slightly stronger in lantern cones.

### Turn 13 — Hero *Ferro* Rim Light, *Osteria* Spill & Dense Rain
![Turn 13](renders/scene_turn_13.png)
- **Upgraded:** Added a soft candlelight rim light kissing the foreground brass *ferro* and crimson bench, added a warm glowing Venetian *osteria* doorway spilling onto the right wet walkway, and boosted lantern-lit rain streaks (`1,900 → 2,600`).
- **Visual Review & Flaws Caught:** Strong overall mood; user requested two targeted realism passes: (1) visibly active raindrops hitting the water surface, and (2) removing the remaining tiny bright blue-white streak right of the foreground gondola stern.

### Turn 14 — Multi-Scale Impact Ripples, 3D Splashes & Stern Glare Diagnosis
![Turn 14](renders/scene_turn_14.png)
- **Upgraded:** Upgraded water shader with 2-layer physical raindrop ripples + specular ripple-crest catchlights, added 82 3D surface splash rings & rising splash crowns, softened `gondolaHullMat`, and dropped `moonLight` during Pass 1 (`1.05 → 0.18`).
- **Visual Review & Flaws Caught:** Confirmed the stern blue-white streak was grazing `moonLight` reflecting off the `DoubleSide` hull underside (cut by ~90%, leaving an ~8% sliver); caught that stroked 2D splash crowns (`\|/`) and uniform 360° white rings looked slightly stamped/graphic in the foreground.

### Turn 15 — 100% Stern Glare Removal & Feathered Directional Water Splashes
![Turn 15](renders/scene_turn_15.png)
- **Upgraded:** Zeroed `moonLight` & `fgSkyFill` during Pass 1 and set `gondolaHullMat.clearcoat = 0`; replaced stroked splash icons with feathered directional crescent impact rings (mimicking real Fresnel wave-crest reflection) + 3 organic asymmetric water-bead droplet burst variants; added 28 subtle raindrop micro-splashes pattering off the wet stone curbs.
- **Visual Review & Flaws Caught:** The stray blue-white light right of the gondola vanished **100%**, and water ripples looked completely organic; foreground airborne raindrop impacts could be slightly clearer where streaks hit the golden reflection pools.

### Turn 16 — Hero Foreground Raindrop Strikes & Final Polish
![Turn 16](renders/scene_turn_16.png)
- **Upgraded:** Added 16 hero foreground raindrop impacts connecting incoming slanted drop streaks directly into glistening water-bead splash pops and tight freshly-struck crescent rings across the foreground canal reflections, and nudged the right *osteria* light slightly back (`z = -7.8`) to soften a sharp curb highlight.
- **Final Result:** `0` console errors/warnings, clean wet reflections, legible active raindrops hitting the canal and curbs, solid carved Venetian stone bridge, gleaming hero gondola, and filmic rainy-night atmosphere.

---

## Takeaway: Diminishing Returns Curve
- **Turns 1–4:** Core scene geometry, camera, lighting, and fixing gross shader/math defects.
- **Turns 5–12:** Highest visual ROI—true planar reflections, authentic architectural detail, volumetric mist, hero props, and filmic grading.
- **Turns 13–16:** Targeted photographic polish (fixing subtle grazing reflection artifacts and foreground raindrop impact legibility). Beyond ~16 turns in single-file procedural Three.js, further jumps require photogrammetry/scanned meshes, 4K PBR asset libraries, or path-traced rendering rather than additional prompt iterations.

---

## External CC0 Asset Upgrade & 7-Pass WebGL2 Ceiling Push (`scene_assets.html`)

To test how far the exact same headless Edge visual render-inspect-correct loop scales when paired with **11 CC0 Poly Haven assets** (`vignaioli_night` 360° Italian rainy-night HDRI, 4× 2K scanned Venetian plaster/brick/mossy-stone/cobblestone PBR sets, and 6× photogrammetry glTF models: `street_lamp_02`, `street_lamp_01`, `Lantern_01`, `potted_plant_01`, `outdoor_table_chair_set_01`, `wine_barrel_01`), we ran **7 sequential visual audit passes** with zoomed forensic crops (`--crops`):

| Pass | Upgrade Focus | Visual Defect Caught & Resolved |
| :---: | :--- | :--- |
| **Pass 1** | Integrated night HDRI, 4× 2K PBR scans & 6× glTF models via threaded local HTTP server (`ThreadingHTTPServer`) | Caught HDRI overexposure, stretched cobblestone UVs, floating upper balcony urn, and single-threaded TCP drops (`ERR_CONNECTION_REFUSED`). |
| **Pass 2** | Calibrated nocturnal exposure (`1.06`, `environmentIntensity: 0.22`), 1:1 square cobblestone UVs & grounded quay dressing | Caught additive puddle decal glare strips and clearcoat HDRI sparkles on damp brick walls. |
| **Pass 3** | Matte damp masonry (`clearcoat: 0.0`, `envMapIntensity: 0.14`) and removed fake additive quay glow planes | Clean 2560×1440 baseline (`0` console errors) matching nocturnal Venice mood. |
| **Pass 4** | Enabled soft PCF shadows (`shadowMap`), `GTAOPass` crevice occlusion, grounded prop contact AO & world-space cobblestone mirror rain puddles (`walkwayMat.onBeforeCompile`) | Caught `geometryNormal` → `nonPerturbedNormal` r170 GLSL rename, **critical `GTAOPass` bug stamping black AO rectangles over transparent halo/splash sprites** (fixed by wrapping `gtaoPass.render` to hide transparent FX), and wall-lantern housing self-shadowing (`skipShadowCast`). |
| **Pass 5** | Recessed 3D window alcoves, slightly ajar louvered Venetian shutters, carved walnut double-leaf water-gate doors with brass ring knockers, 2K weathered Istrian stone across all quoins/sills/bridge voussoirs, salt-weathered oak *paline* with brass collars, and beveled hammered stainless steel *Ferro da Prua* + tufted velvet + mahogany floorboards | Zoomed crops revealed the broad steel *Ferro* face reading too dark against the doorway, the stone bridge arch falling slightly into shadow, and one narrow ground-floor shutter touching a doorway arch. |
| **Pass 6** | Dramatic moonlit silver-indigo stormy cloud break silhouetting the skyline, 3-bay Romanesque arched campanile loggia belfry with dark bronze church bell & golden cross finial, boosted bridge arch masonry lighting & drifting canal mist, dual-temperature *Ferro* sheen, rainwater drips & ground-floor shutter/door guard | Zoomed crops showed the 9 central keystone rain drips reading too evenly spaced like a tiny comb; tuned belfry uplight, *Ferro* specular gradient, walnut door panel relief, and water reflection balance. |
| **Pass 7** | Asymmetric organic bridge rain trickles, dual-temperature cool/warm metallic *Ferro* rim lights, lifted Romanesque belfry & bridge glow, crisp walnut moldings & 4K side-by-side comparison board (`venice_procedural_vs_assets.png`) | Verified all 3 zoomed audit crops + 4K comparison board (`0` console errors, `0` layout overflows). |

![Venice Procedural vs. External CC0 Assets + WebGL2 Ceiling Comparison](renders/venice_procedural_vs_assets.png)
