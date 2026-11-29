# Robot mascot studio

An original, stylized robot mascot for the portfolio, built as a real, editable 3D asset, with an isolated
Three.js preview for inspecting it. Nothing here touches the portfolio website. This folder sits beside
`portfolio-website/`, not inside it.

![Front](../renders/front.png)

## What's here

| Path | What it is |
| --- | --- |
| `model/robot_mascot.blend` | Editable Blender 4.5 source: 140 named parts, 13 materials, the `Rig_Mascot` armature, 4 actions, a studio camera/lights/backdrop |
| `export/robot_mascot.glb` | Web asset: meshes, PBR materials, 41-joint node hierarchy, 4 animation clips, 3 morph targets |
| `scripts/build_character.py` | Builds the character, rig and clips from scratch, saves the `.blend` and exports the `.glb` |
| `scripts/render_views.py` | Cycles QA renders of the real model (turntable views, close-ups, poses) |
| `renders/` | Final renders from Blender; `renders/viewer/` holds screenshots taken in the browser preview plus `qa-report.json` |
| `preview/` | Standalone viewer (`index.html`, `main.js`, `style.css`, `assets/vendor/three` = Three.js r170, vendored) |
| `serve.mjs` | Zero-dependency local server, bound to 127.0.0.1 |
| `tools/` | Dev-only Node tooling: GLB validation, browser QA, contact sheets, Three.js vendoring |
| `reference/robot-reference.jpg` | Copy of the supplied reference image (the original in Downloads is untouched) |
| `QA_CHECKLIST.md` | What was tested, how, and the results |

## Open the preview

```bash
cd "D:/Claude Work/Portfolio Work/robot-mascot-studio"
node serve.mjs
# open http://127.0.0.1:5174/preview/
```

Node 18 or newer is all you need. Opening `preview/index.html` straight from disk won't work, because browsers block
model requests from `file://` pages. The preview detects this and explains the fix.

Controls: drag (or one-finger swipe) to orbit, scroll or pinch to zoom. The dock has **Motion** (Idle, Wave,
Explain, Point), **Face** (Default, Happy, Speaking, Thinking) and **View** (Front, Side, Back, reset, turntable).
With the 3D view focused, the arrow keys orbit, `+`/`-` zoom, `R` resets and `T` toggles the turntable.
**Asset details** shows live stats read from the loaded GLB.

## Rebuild the asset

Blender 4.5 LTS portable was downloaded to `D:/Claude Work/tools/blender-4.5.15-windows-x64/` (outside the project).

```bash
B="D:/Claude Work/tools/blender-4.5.15-windows-x64/blender.exe"
"$B" -b --factory-startup -P scripts/build_character.py      # -> model/*.blend + export/*.glb  (~15 s)
"$B" -b model/robot_mascot.blend -P scripts/render_views.py   # -> renders/*.png  (GPU, ~3 min)
cd tools && npm install && npm run validate && npm run qa       # validator + headless browser QA
```

Useful knobs at the top of `build_character.py`: `DETAIL` (tessellation, the main triangle-count lever), `LIFT`
(leg length), `HS` (hand scale). Materials are in the `M` table, and eye and mouth placement is in the face section.

## Character design

- **Silhouette:** a large, softly squared head (superellipsoid, exponent 2.7) at about 42% of head-top height
  (0.41 m of 0.975 m; 1.07 m including antennae), an egg-shaped chest that widens toward the shoulders, a
  graphite waist joint, a tapered hip block, short legs and rounded boots with toe spring.
- **Head:** the shell is two real pieces, a front mask and a rear cap. They meet at a seam with a
  visible gap and rolled edges, and the antenna collars sit on that seam. The visor is an actual opening with a
  rolled lip. Inside it, a domed black glass surface is recessed behind a swept copper bezel. The ear modules
  are layered lathe parts (graphite base, ivory rim, copper ring, terraced graphite core, small amber ring).
  The crown has a cyan indicator slot. The back has a service port and three vents.
- **Face:** the eyes (amber ring, glossy dark pupil, two glints) and the smile are raised solid geometry,
  projected onto the curved glass so they stay crisp at grazing angles. They are separate objects on their
  own bones.
- **Body:** chest power core (copper bezel, glass, cyan ring), side seams, a conformal back hatch with
  vents, a pelvis seam.
- **Arms and hands:** shoulder ball with copper disc, upper arm, elbow ball with copper ring, flared forearm with
  copper cuff, wrist ball, palm with amber palm light and a graphite back plate. Each hand has three two-segment
  fingers plus a two-segment thumb, with metal hinge pins and domed ivory tips.
- **Legs:** hip ball, thigh, knee ball with copper caps on both sides, flared shin, ankle cuff with copper ring,
  boot, rubber sole, copper sole stripe.
- **Materials:** Principled BSDF only, so everything maps to glTF PBR. Ivory shell with clear coat, graphite,
  dark metal, copper (metallic), black visor glass with clear coat, cavity black, rubber, and emissive amber, cream
  and cyan. No image textures or UV maps are needed: every surface is a solid PBR material.

## Rig and animation

- **Strategy:** each rigid shell part is a separate object bone-parented to `Rig_Mascot`, so shells never
  stretch or deform. That suits a hard-surface robot better than skinning. In the GLB the parts are children of
  joint nodes. The exporter also writes an unused skin record, which is harmless.
- **Bones (41):** `root, pelvis, spine, chest, neck, head, eye_L/R, mouth, antenna_L/R, clavicle_L/R,
  upper_arm_L/R, forearm_L/R, hand_L/R, finger_{index,middle,little}_{01,02}_L/R, thumb_{01,02}_L/R, thigh_L/R,
  shin_L/R, foot_L/R`. Rolls are aligned so each limb's local axes are predictable.
- **Clips** (30 fps, every bone keyed, each starting and ending on the idle pose so they cross-fade cleanly):

  | Clip | Length | What it does |
  | --- | --- | --- |
  | `Idle` | 4.0 s, loops | Breathing bob, gentle head sway, antenna follow-through, a blink |
  | `Wave` | 3.0 s | Right hand comes up beside the cheek, palm forward, three waves, head tilts, eyes soften |
  | `Explain` | 3.5 s | Both forearms forward with palms up, alternating beats, small nods, mouth moves |
  | `Point` | 3.0 s | Right arm points out to the side with index finger extended; head, torso and eyes follow |

- **Expressions:** the eye parts carry a `Happy` morph (the eye folds into a smiling crescent and the glints
  hide); the mouth carries `Talk` and `Flat`. Eye bones scale (blink) and translate (look direction); the
  mouth bone scales. *Curious* and *attentive* can be built from eye bone offsets; *thinking* is `Flat`
  plus an upward eye offset.

## Orientation and scale

Metres. Feet on the ground plane, origin between the feet. In Blender the character faces -Y with its left on +X.
In glTF/Three.js (Y-up) it faces +Z, toward a default camera. No scaling is needed on load.

## For the later portfolio integration (not done here)

- Load the GLB with `GLTFLoader`, play clips with `AnimationMixer`, and drive expressions through
  `mesh.morphTargetDictionary` (`Happy`, `Talk`, `Flat`). `preview/main.js` shows each of these.
- The asset is 140 meshes, which means 140 draw calls. For mobile, consider merging parts that share both a bone
  and a material at build time, and/or `gltf-transform optimize --compress meshopt`. Both are untested here.
- The preview's lighting (RoomEnvironment, warm key, two rims, AgX tone mapping) is a good starting point for
  the site scene.
