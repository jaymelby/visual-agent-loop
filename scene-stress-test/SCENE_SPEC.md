# 3D Scene Stress-Test Specification

## Objective
Stress-test the visual render-inspect-correct loop on a complex, photorealistic 3D WebGL scene in `scene-stress-test/scene.html`:
> "A narrow canal in Venice on a rainy night with warm streetlights glowing, wet reflections, moored gondolas, an arched stone bridge, and a distant campanile silhouette."

## Why This Stress Test Matters
Unlike 2D enterprise UIs, a 3D night scene pushes every link in the pipeline simultaneously:
- Hardware WebGL2 / D3D11 compilation & shader validation
- Procedural PBR canvas normal, bump, and roughness maps (zero external asset fragility)
- Real-time post-processing (`EffectComposer`, `UnrealBloomPass`, ACES Filmic tone mapping, vignette)
- Iterative visual debugging of exposure, geometry placement, reflections, and rain visibility

## Command
Run from workspace root using the project virtual environment:
```powershell
.\.venv\Scripts\python.exe scene-stress-test\render_scene.py <N> scene.html
```

## 4-Turn Stress-Test Pacing
- **Turn 1 (Canal, Camera, Water Shader & Venetian Facades):** Perspective camera low over the canal, deep wet night sky/fog, dark rippled reflective canal water, stone *fondamenta* walkways, varied multi-story Venetian facades with shuttered/glowing windows, and an arched masonry bridge + distant San Marco-style campanile.
- **Turn 2 (PBR Wetness, Lanterns, Bloom & Mooring Poles):** Procedural weathered brick/plaster bump & roughness maps, wet specular walkways, wrought-iron wall lanterns with warm sodium-vapor `PointLight`s + `UnrealBloomPass` halos, striped Venetian *paline* mooring poles, and realistic reflections.
- **Turn 3 (Gondolas, Balconies, Rain & Splash Ripples):** Two curved black-lacquered moored gondolas with brass *ferro* prow ornaments, wrought-iron Juliet balconies, slanted lantern-lit rain streaks, and water splash rings.
- **Turn 4 (Photographic Polish & Exposure Balance):** Final lighting/shadow contrast, subtle filmic vignette & atmospheric mist around the bridge arch, and visual inspection verification with 0 console warnings/errors.
