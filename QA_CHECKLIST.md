# QA checklist

Run on 2026-11-06, Windows 11, RTX 3050 Laptop GPU, Blender 4.5.15 LTS, Three.js r170, headless Chrome (puppeteer-core).
Raw browser results: `renders/viewer/qa-report.json`. Overview of all Blender renders: `renders/contact-sheet.png`.

Legend: **PASS** = tested and passed. **NOT TESTED** = could not be performed here (reason given).

## Measured stats

| Metric | Value |
| --- | --- |
| Triangles | 144,314 (target 50–100k, see note) |
| Vertices | 72,658 |
| Meshes / draw calls | 140 |
| Materials | 13 (no image textures) |
| Bones / joints | 41 |
| Animation clips | Idle 4.0 s loop, Wave 3.0 s, Explain 3.5 s, Point 3.0 s |
| Morph targets | Happy (8 eye parts), Talk, Flat (mouth) |
| `export/robot_mascot.glb` | 3,114,716 bytes (2.97 MB), target < 15 MB |
| `model/robot_mascot.blend` | 1,289,305 bytes (compressed, studio HDRI packed) |
| Height | 0.975 m to the top of the head, 1.07 m to the antenna tips; head shell 0.41 m (about 42%) |

**Triangle note:** the count is over the 100k target. The cost is the rounded fillets on 140 separate parts (joint
rings, ear terraces, bezels, finger hinges) plus a 120-segment head silhouette. At 144k it stays real-time even on the
laptop GPU used here. Lowering `DETAIL` in `scripts/build_character.py` from 0.62 to about 0.45 should get close to
100k, at the cost of faceting on the small round parts.

## Required checks

| # | Check | Result | How |
| --- | --- | --- | --- |
| 1 | A real 3D model was produced | PASS | 140 mesh objects built from analytic surfaces, lathes and sweeps; closed solids, consistent outward normals |
| 2 | Cute, stylized robotic aesthetic | PASS | Reviewed in 15 Cycles renders plus browser captures |
| 3 | No human skin, face or hair | PASS | Face is a glass visor with emissive eye rings and a smile; no human features anywhere |
| 4 | Front, side, back and three-quarter views coherent | PASS | `renders/front, side, back, three-quarter, three-quarter-back, left-three-quarter, high-angle, low-angle` |
| 5 | Head, shell, display, eyes, smile, limbs, fingers, joints, feet finished | PASS | Close-ups: `face-closeup`, `top-closeup`, `hand-closeup`; back has a port, vents and a hatch |
| 6 | Model opens in its source application | PASS (headless) | The `.blend` was reopened by Blender 4.5 for every render pass. The Blender GUI was not opened |
| 7 | GLB loads in the standalone preview | PASS | Browser QA: 144,314 triangles, 140 meshes, 41 bones, 4 clips read from the loaded file |
| 8 | Full horizontal orbit | PASS | 8 stops at 45° steps (`renders/viewer/orbit-*.png`), plus mouse drag, touch drag, arrow keys |
| 9 | Zoom and reset work | PASS | Wheel zoom 2.89 → 1.22 m, clamped at 1.22 m (no clipping into the model); reset returns to theta −0.52 rad, phi 1.40 rad |
| 10 | Materials, orientation and scale correct | PASS | Faces +Z in Three.js, feet on y = 0, 1.07 m tall; ivory, copper, black glass and amber emissives all survive export (KHR clearcoat, emissive_strength, specular) |
| 11 | Rig and clips work | PASS | Each clip triggered by its real button, verified playing, and verified to return to Idle; captures `renders/viewer/clip-*.png`. Faces Happy, Speaking and Thinking verified (`face-*.png`) |
| 12 | Preview adapts to viewport sizes | PASS | 1440×900, 1024×700, 820×1180, 390×844 (2×, touch): canvas fills the viewport, no horizontal scroll, every dock control visible, targets ≥ 44 px |
| 13 | No unresolved console errors | PASS | Desktop, laptop, tablet and mobile all clean; no failed requests |
| 14 | Deliverables exist at the stated paths | PASS | See README "What's here" |
| 15 | Stats recorded | PASS | Table above |

## Extra checks

| Check | Result |
| --- | --- |
| Khronos glTF-Validator | PASS: 0 errors, 0 warnings, 1 info (exporter wrote an unused skin record; harmless) |
| No external texture paths | PASS: the GLB has no images; the `.blend` packs its only image (studio HDRI) |
| Missing-GLB error state | PASS: clear "not found" message with fix steps (`renders/viewer/error-state.png`) |
| `file://` and no-WebGL messages | Implemented, NOT TESTED (code paths exist in `preview/main.js`) |
| Turntable on/off | PASS |
| Low angle cannot go under the floor | PASS (polar angle clamped at 1.70 rad) |
| Portfolio website untouched | PASS: all work is in `robot-mascot-studio/`; `portfolio-website/` was only read (to match its Inter font) |

## Not tested

- Real phones and tablets (only emulated in headless Chrome), Safari, and Firefox.
- The Blender GUI (only headless Blender was used).
- Draco or meshopt-compressed variants (none were produced).

## Known issues

- **Render flaw:** in the front and low-angle renders, the fill light's reflection lands across one eye. This is
  render lighting only; the asset is fine.
- **Hand close-up:** the hand-close-up render is poorly framed.
- **Draw calls:** 140 draw calls; merging parts would help mobile performance.
- **Hands:** three fingers plus a thumb (a stylized choice) rather than the reference's four.
- **Animation polish:** the clips are authored procedurally and are smooth, but an animator pass would add more personality.
