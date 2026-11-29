<div align="center">

# 🤖 Robot Mascot Studio

### A premium, cute 3D robot mascot: fully rigged, animated, and ready for the web

<img src="renders/front.png" alt="Robot mascot, front view" width="420">

<br>

<!-- Tooling -->
<a href="https://www.blender.org/"><img src="https://img.shields.io/badge/Blender-4.5_LTS-E87D0D?style=for-the-badge&logo=blender&logoColor=white" alt="Blender 4.5 LTS"></a>
<a href="https://threejs.org/"><img src="https://img.shields.io/badge/Three.js-r170-000000?style=for-the-badge&logo=threedotjs&logoColor=white" alt="Three.js r170"></a>
<a href="https://www.khronos.org/gltf/"><img src="https://img.shields.io/badge/glTF_2.0-GLB-5A9A3B?style=for-the-badge&logo=khronosgroup&logoColor=white" alt="glTF 2.0 GLB"></a>
<a href="https://nodejs.org/"><img src="https://img.shields.io/badge/Node.js-18%2B-339933?style=for-the-badge&logo=nodedotjs&logoColor=white" alt="Node.js 18+"></a>

<!-- Languages -->
<img src="https://img.shields.io/badge/Python-bpy-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python bpy">
<img src="https://img.shields.io/badge/JavaScript-ES_Modules-F7DF1E?style=flat-square&logo=javascript&logoColor=black" alt="JavaScript ES Modules">
<img src="https://img.shields.io/badge/HTML5-E34F26?style=flat-square&logo=html5&logoColor=white" alt="HTML5">
<img src="https://img.shields.io/badge/CSS3-1572B6?style=flat-square&logo=css3&logoColor=white" alt="CSS3">
<img src="https://img.shields.io/badge/Cycles-GPU_Renders-D0844F?style=flat-square&logo=blender&logoColor=white" alt="Cycles GPU renders">
<img src="https://img.shields.io/badge/Puppeteer-Browser_QA-40B5A4?style=flat-square&logo=puppeteer&logoColor=white" alt="Puppeteer browser QA">

<!-- Asset stats -->
<img src="https://img.shields.io/badge/Triangles-144k-EEE8DC?style=flat-square&labelColor=1C2127" alt="144k triangles">
<img src="https://img.shields.io/badge/Bones-41-EEE8DC?style=flat-square&labelColor=1C2127" alt="41 bones">
<img src="https://img.shields.io/badge/Clips-4-EEE8DC?style=flat-square&labelColor=1C2127" alt="4 animation clips">
<img src="https://img.shields.io/badge/GLB-2.97_MB-EEE8DC?style=flat-square&labelColor=1C2127" alt="GLB 2.97 MB">
<img src="https://img.shields.io/badge/glTF_Validator-0_errors-2EA44F?style=flat-square&labelColor=1C2127" alt="glTF Validator: 0 errors">

<!-- Status -->
<img src="https://img.shields.io/badge/Status-Complete-2EA44F?style=for-the-badge" alt="Status: Complete">
<img src="https://img.shields.io/badge/QA-15%2F15_Passed-2EA44F?style=for-the-badge" alt="QA 15 of 15 passed">
<a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-F5C542?style=for-the-badge" alt="License: MIT"></a>

<br><br>

[Overview](#-overview) ·
[Features](#-key-features--design-highlights) ·
[Screenshots](#-screenshots--visual-showcase) ·
[Tech Stack](#%EF%B8%8F-tech-stack--3d-pipeline) ·
[Structure](#-folder-structure) ·
[Getting Started](#-installation-local-preview--usage) ·
[License](#-license) ·
[Author](#-author--contact)

</div>

---

## 📖 Overview

**Robot Mascot Studio** is an original, stylized robot character built as a real, editable 3D asset. It is not
a static render or a stand-in model. The whole character (geometry, materials, rig and animation) is generated
**procedurally from a single Python script** inside Blender. The script saves an editable `.blend` source and a
web-ready `.glb` file. A standalone **Three.js studio viewer** lets you orbit the robot, play its animation clips
and switch its facial expressions in the browser.

The design follows a friendly, product-style look: an ivory clear-coat shell, copper trim, graphite joints and a
glossy black glass visor with glowing amber eyes and a smile. There are no human features. The face is a display.

<table>
<tr>
<td width="50%">

**🎯 What you get**

- Editable Blender source with 140 named parts
- Web-ready GLB with PBR materials
- 41-bone rig with 4 animation clips
- 3 morph targets for facial expressions
- Interactive, responsive 3D viewer
- Reproducible build and render pipeline

</td>
<td width="50%">

**📐 At a glance**

| | |
| --- | --- |
| Height | 0.975 m (1.07 m with antennae) |
| Units | Metres, feet on the ground |
| Facing | +Z in Three.js (toward the camera) |
| Textures | None: pure PBR materials |
| GLB size | 2.97 MB (target < 15 MB) |

</td>
</tr>
</table>

---

## ✨ Key Features & Design Highlights

### 🎨 Character design

| Part | Details |
| --- | --- |
| **Silhouette** | Large, softly squared superellipsoid head (about 42% of body height), egg-shaped chest, graphite waist joint, short legs and rounded boots with toe spring |
| **Head** | Two-piece shell (front mask + rear cap) with a real seam gap. The visor is an actual opening with a rolled lip, recessed domed black glass and a swept copper bezel. Layered ear modules, a cyan crown indicator, and a rear service port with vents |
| **Face** | Raised solid eyes (amber ring, glossy pupil, two glints) and a smile, projected onto the curved glass so they stay crisp at grazing angles |
| **Body** | Chest power core (copper bezel, glass, cyan ring), side seams, a conformal back hatch with vents and a pelvis seam |
| **Hands** | Three two-segment fingers plus a thumb, with metal hinge pins, domed ivory tips and an amber palm light |
| **Legs** | Hip and knee balls with copper caps, flared shins, ankle cuffs, rubber soles with a copper stripe |

### 🧪 Materials

13 **Principled BSDF** materials that map 1:1 to glTF PBR: ivory shell with clear coat, graphite, dark metal,
metallic copper, black visor glass with clear coat, cavity black, rubber, and emissive amber, cream and cyan.
No image textures or UV maps are needed. Exported with `KHR_materials_clearcoat`, `KHR_materials_emissive_strength`
and `KHR_materials_specular`.

### 🦴 Rig & animation

Each rigid shell part is bone-parented to the `Rig_Mascot` armature, so hard surfaces never stretch or deform.

| Clip | Length | What it does |
| --- | --- | --- |
| 🔁 `Idle` | 4.0 s, loops | Breathing bob, gentle head sway, antenna follow-through, a blink |
| 👋 `Wave` | 3.0 s | Right hand rises beside the cheek, three waves, head tilt, softened eyes |
| 🗣️ `Explain` | 3.5 s | Both forearms forward with palms up, alternating beats, nods, mouth moves |
| 👉 `Point` | 3.0 s | Right arm points to the side with the index finger out; head, torso and eyes follow |

All clips run at 30 fps and start and end on the idle pose, so they cross-fade cleanly.

| Morph target | On | Effect |
| --- | --- | --- |
| `Happy` | Eyes | Eyes fold into smiling crescents and the glints hide |
| `Talk` | Mouth | Open, speaking mouth |
| `Flat` | Mouth | Neutral line (combined with an upward glance for *Thinking*) |

### 🖥️ Studio viewer

- 🔄 Full 360° orbit with mouse, touch or arrow keys, and clamped zoom that never clips into the model
- 🎬 **Motion** dock: Idle · Wave · Explain · Point
- 😊 **Face** dock: Default · Happy · Speaking · Thinking
- 🎥 **View** presets: Front · Side · Back · Reset · Turntable
- 📊 **Asset details** panel with live stats read from the loaded GLB
- 💡 Studio lighting: RoomEnvironment, warm key, cool fill, two rim lights, AgX tone mapping, soft shadows
- 📱 Responsive from 390 px phones to 1440 px desktops, with touch targets of at least 44 px
- ♿ Keyboard controls, ARIA labels, `prefers-reduced-motion` support, and clear error states for a missing GLB, `file://` and no WebGL
- 📦 Fully offline: Three.js r170 is vendored, so there is no CDN dependency

---

## 📸 Screenshots & Visual Showcase

### 🌐 Interactive viewer

<div align="center">
<img src="renders/viewer/desktop-default.png" alt="Studio viewer on desktop" width="90%">
<br><sub><b>Studio viewer</b>: motion, face and view controls docked at the bottom</sub>
</div>

<br>

<table>
<tr>
<td align="center"><img src="renders/viewer/desktop-details.png" alt="Asset details panel" width="100%"><br><sub>Asset details panel</sub></td>
<td align="center"><img src="renders/viewer/laptop.png" alt="Laptop layout" width="100%"><br><sub>Laptop layout</sub></td>
</tr>
<tr>
<td align="center"><img src="renders/viewer/tablet.png" alt="Tablet layout" width="60%"><br><sub>Tablet (820 × 1180)</sub></td>
<td align="center"><img src="renders/viewer/mobile.png" alt="Mobile layout" width="45%"><br><sub>Mobile (390 × 844)</sub></td>
</tr>
</table>

### 🎞️ Turntable (Blender Cycles)

<table>
<tr>
<td align="center"><img src="renders/front.png" alt="Front" width="100%"><br><sub>Front</sub></td>
<td align="center"><img src="renders/three-quarter.png" alt="Three-quarter" width="100%"><br><sub>Three-quarter</sub></td>
<td align="center"><img src="renders/side.png" alt="Side" width="100%"><br><sub>Side</sub></td>
<td align="center"><img src="renders/back.png" alt="Back" width="100%"><br><sub>Back</sub></td>
</tr>
<tr>
<td align="center"><img src="renders/three-quarter-back.png" alt="Three-quarter back" width="100%"><br><sub>Three-quarter back</sub></td>
<td align="center"><img src="renders/left-three-quarter.png" alt="Left three-quarter" width="100%"><br><sub>Left three-quarter</sub></td>
<td align="center"><img src="renders/high-angle.png" alt="High angle" width="100%"><br><sub>High angle</sub></td>
<td align="center"><img src="renders/low-angle.png" alt="Low angle" width="100%"><br><sub>Low angle</sub></td>
</tr>
</table>

### 💃 Poses

<table>
<tr>
<td align="center"><img src="renders/pose-wave.png" alt="Wave pose" width="100%"><br><sub>👋 Wave</sub></td>
<td align="center"><img src="renders/pose-explain.png" alt="Explain pose" width="100%"><br><sub>🗣️ Explain</sub></td>
<td align="center"><img src="renders/pose-point.png" alt="Point pose" width="100%"><br><sub>👉 Point</sub></td>
<td align="center"><img src="renders/pose-idle-blink.png" alt="Idle blink" width="100%"><br><sub>😌 Idle blink</sub></td>
</tr>
</table>

### 😊 Expressions (live in the viewer)

<table>
<tr>
<td align="center"><img src="renders/viewer/face-default.png" alt="Default face" width="100%"><br><sub>Default</sub></td>
<td align="center"><img src="renders/viewer/face-happy.png" alt="Happy face" width="100%"><br><sub>Happy</sub></td>
<td align="center"><img src="renders/viewer/face-speaking.png" alt="Speaking face" width="100%"><br><sub>Speaking</sub></td>
<td align="center"><img src="renders/viewer/face-thinking.png" alt="Thinking face" width="100%"><br><sub>Thinking</sub></td>
</tr>
</table>

### 🔍 Details

<table>
<tr>
<td align="center"><img src="renders/face-closeup.png" alt="Face close-up" width="100%"><br><sub>Visor and eyes</sub></td>
<td align="center"><img src="renders/top-closeup.png" alt="Top close-up" width="100%"><br><sub>Crown, seam and antennae</sub></td>
<td align="center"><img src="renders/hand-closeup.png" alt="Hand close-up" width="100%"><br><sub>Hand</sub></td>
</tr>
</table>

<details>
<summary><b>🔄 360° orbit captured in the browser (8 stops)</b></summary>
<br>
<table>
<tr>
<td align="center"><img src="renders/viewer/orbit-000.png" alt="Orbit 0°" width="100%"><br><sub>0°</sub></td>
<td align="center"><img src="renders/viewer/orbit-045.png" alt="Orbit 45°" width="100%"><br><sub>45°</sub></td>
<td align="center"><img src="renders/viewer/orbit-090.png" alt="Orbit 90°" width="100%"><br><sub>90°</sub></td>
<td align="center"><img src="renders/viewer/orbit-135.png" alt="Orbit 135°" width="100%"><br><sub>135°</sub></td>
</tr>
<tr>
<td align="center"><img src="renders/viewer/orbit-180.png" alt="Orbit 180°" width="100%"><br><sub>180°</sub></td>
<td align="center"><img src="renders/viewer/orbit-225.png" alt="Orbit 225°" width="100%"><br><sub>225°</sub></td>
<td align="center"><img src="renders/viewer/orbit-270.png" alt="Orbit 270°" width="100%"><br><sub>270°</sub></td>
<td align="center"><img src="renders/viewer/orbit-315.png" alt="Orbit 315°" width="100%"><br><sub>315°</sub></td>
</tr>
</table>
</details>

<details>
<summary><b>🎬 Animation clips, viewer angles and error state</b></summary>
<br>
<table>
<tr>
<td align="center"><img src="renders/viewer/clip-wave.png" alt="Wave clip" width="100%"><br><sub>Wave clip</sub></td>
<td align="center"><img src="renders/viewer/clip-explain.png" alt="Explain clip" width="100%"><br><sub>Explain clip</sub></td>
<td align="center"><img src="renders/viewer/clip-point.png" alt="Point clip" width="100%"><br><sub>Point clip</sub></td>
</tr>
<tr>
<td align="center"><img src="renders/viewer/angle-high.png" alt="High angle in viewer" width="100%"><br><sub>High angle</sub></td>
<td align="center"><img src="renders/viewer/angle-low.png" alt="Low angle in viewer" width="100%"><br><sub>Low angle (clamped above floor)</sub></td>
<td align="center"><img src="renders/viewer/zoom-closest.png" alt="Closest zoom" width="100%"><br><sub>Closest zoom</sub></td>
</tr>
<tr>
<td align="center" colspan="3"><img src="renders/viewer/error-state.png" alt="Missing GLB error state" width="60%"><br><sub>Friendly error state when the GLB is missing</sub></td>
</tr>
</table>
</details>

<details>
<summary><b>🗂️ Full contact sheet and design reference</b></summary>
<br>
<div align="center">
<img src="renders/contact-sheet.png" alt="Contact sheet of all Blender renders" width="100%">
<br><sub>All 15 Cycles renders</sub>
<br><br>
<img src="reference/robot-reference.jpg" alt="Design reference image" width="40%">
<br><sub>Original design reference</sub>
</div>
</details>

---

## 🛠️ Tech Stack & 3D Pipeline

| Layer | Technology | Role |
| --- | --- | --- |
| 🧱 Modeling | ![Blender](https://img.shields.io/badge/Blender_4.5-E87D0D?style=flat-square&logo=blender&logoColor=white) ![Python](https://img.shields.io/badge/Python_(bpy)-3776AB?style=flat-square&logo=python&logoColor=white) | Procedural geometry (superellipsoids, lathes, sweeps), materials, rig, actions |
| 📸 Rendering | ![Cycles](https://img.shields.io/badge/Cycles-OptiX_%2F_CUDA-76B900?style=flat-square&logo=nvidia&logoColor=white) | 1200 × 1500 QA renders, 160 samples, denoised, AgX color |
| 📦 Export | ![glTF](https://img.shields.io/badge/glTF_2.0-GLB-5A9A3B?style=flat-square&logo=khronosgroup&logoColor=white) | Meshes, PBR materials, joint hierarchy, clips, morph targets |
| 🌐 Viewer | ![Three.js](https://img.shields.io/badge/Three.js_r170-000000?style=flat-square&logo=threedotjs&logoColor=white) ![HTML5](https://img.shields.io/badge/HTML5-E34F26?style=flat-square&logo=html5&logoColor=white) ![CSS3](https://img.shields.io/badge/CSS3-1572B6?style=flat-square&logo=css3&logoColor=white) | GLTFLoader, AnimationMixer, OrbitControls, RoomEnvironment |
| 🖧 Server | ![Node.js](https://img.shields.io/badge/Node.js-339933?style=flat-square&logo=nodedotjs&logoColor=white) | Zero-dependency static server bound to `127.0.0.1` |
| ✅ QA | ![Puppeteer](https://img.shields.io/badge/Puppeteer-40B5A4?style=flat-square&logo=puppeteer&logoColor=white) ![Khronos](https://img.shields.io/badge/glTF_Validator-5A9A3B?style=flat-square&logo=khronosgroup&logoColor=white) | Headless browser checks and Khronos validation |

### 🔧 Pipeline

```mermaid
flowchart LR
    A["🐍 build_character.py<br/><sub>Blender · bpy</sub>"] --> B["🧱 robot_mascot.blend<br/><sub>editable source</sub>"]
    A --> C["📦 robot_mascot.glb<br/><sub>web asset</sub>"]
    B --> D["📸 render_views.py<br/><sub>Cycles GPU</sub>"]
    D --> E["🖼️ renders/*.png"]
    C --> F["🌐 preview/<br/><sub>Three.js viewer</sub>"]
    C --> G["✅ validate-glb.mjs<br/><sub>Khronos validator</sub>"]
    F --> H["🤖 browser-qa.mjs<br/><sub>Puppeteer</sub>"]
    H --> I["🖼️ renders/viewer/*.png<br/>📋 qa-report.json"]
```

### 📊 Asset specifications

| Metric | Value |
| --- | --- |
| Triangles | 144,314 |
| Vertices | 72,658 |
| Meshes / draw calls | 140 |
| Materials | 13 (no image textures) |
| Bones / joints | 41 |
| Animation clips | 4 (Idle, Wave, Explain, Point) |
| Morph targets | 3 (Happy, Talk, Flat) |
| `export/robot_mascot.glb` | 3,114,716 bytes (2.97 MB) |
| `model/robot_mascot.blend` | 1,289,305 bytes (compressed) |
| glTF Validator | 0 errors, 0 warnings |

---

## 📁 Folder Structure

```text
robot-mascot-studio/
├── 📄 README.md                  ← you are here
├── 📜 LICENSE                    ← MIT License
├── 📋 QA_CHECKLIST.md            ← what was tested, how, and the results
├── 🖧 serve.mjs                  ← zero-dependency local server (127.0.0.1:5174)
├── 📚 docs/
│   └── README.md                 ← detailed asset and rig documentation
├── 🧱 model/
│   └── robot_mascot.blend        ← editable Blender 4.5 source (140 parts, rig, 4 actions, studio)
├── 📦 export/
│   └── robot_mascot.glb          ← web asset (PBR, 41 joints, 4 clips, 3 morph targets)
├── 🐍 scripts/
│   ├── build_character.py        ← builds the model, rig and clips, saves .blend and exports .glb
│   └── render_views.py           ← Cycles turntable, close-up and pose renders
├── 🌐 preview/
│   ├── index.html                ← studio viewer page
│   ├── main.js                   ← scene, lighting, controls, clips, expressions
│   ├── style.css                 ← responsive dock and panel styling
│   └── assets/vendor/three/      ← vendored Three.js r170 (MIT)
├── 🧰 tools/                      ← dev-only Node tooling
│   ├── package.json
│   ├── validate-glb.mjs          ← Khronos glTF validation
│   ├── browser-qa.mjs            ← headless browser QA and screenshots
│   ├── contact-sheet.mjs         ← builds the render contact sheet
│   └── vendor-three.mjs          ← copies Three.js modules into preview/
├── 🖼️ renders/
│   ├── *.png                     ← 15 Cycles renders + contact-sheet.png
│   └── viewer/                   ← browser screenshots + qa-report.json
└── 🎨 reference/
    └── robot-reference.jpg       ← design reference image
```

---

## 🚀 Installation, Local Preview & Usage

### ✅ Prerequisites

| Requirement | Needed for |
| --- | --- |
| [Node.js 18+](https://nodejs.org/) | Running the viewer (required) |
| A WebGL 2 browser | Chrome, Edge, Firefox or Safari |
| [Blender 4.5 LTS](https://www.blender.org/download/lts/) | Rebuilding or re-rendering the model (optional) |
| Chrome or Edge installed locally | Browser QA tools (optional) |

### 1️⃣ Clone the repository

```bash
git clone https://github.com/Abtahi360/Premium-cute-robot-mascot-3D-character.git
cd Premium-cute-robot-mascot-3D-character
```

### 2️⃣ Start the viewer

```bash
node serve.mjs
```

Then open **<http://127.0.0.1:5174/preview/>** in your browser. Set `PORT` to use a different port, for example `PORT=8080 node serve.mjs`.

> [!NOTE]
> Opening `preview/index.html` directly from disk does not work, because browsers block model requests from
> `file://` pages. The viewer detects this and shows how to fix it. Any static server works too, for example
> `npx serve .` or `python -m http.server`, opened at `/preview/`.

### 🎮 Controls

| Action | Mouse / touch | Keyboard (3D view focused) |
| --- | --- | --- |
| Orbit | Drag / one-finger swipe | `←` `→` `↑` `↓` |
| Zoom | Scroll / pinch | `+` / `-` |
| Reset view | ⟲ button | `R` |
| Turntable | Turntable button | `T` |
| Play a clip | Motion dock | — |
| Change expression | Face dock | — |

### 🧱 Rebuild the model (optional)

```bash
# Path to your Blender 4.5 executable
B="/path/to/blender"

"$B" -b --factory-startup -P scripts/build_character.py      # → model/*.blend + export/*.glb  (~15 s)
"$B" -b model/robot_mascot.blend -P scripts/render_views.py   # → renders/*.png  (GPU, ~3 min)
"$B" -b model/robot_mascot.blend -P scripts/render_views.py -- --quick --only front,side   # fast preview
```

Useful settings at the top of `scripts/build_character.py`:

| Setting | Default | Effect |
| --- | --- | --- |
| `DETAIL` | `0.62` | Tessellation, the main triangle-count lever (about `0.45` gives roughly 100k triangles) |
| `LIFT` | `0.025` | Extra leg length |
| `HS` | `1.38` | Hand scale |

### 🧪 Validate and run QA (optional)

```bash
cd tools
npm install
npm run validate   # Khronos glTF-Validator summary
npm run inspect    # gltf-transform inspection
npm run qa         # headless browser QA → renders/viewer/ + qa-report.json
```

### 🧩 Use the mascot in your own Three.js scene

```js
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const gltf = await new GLTFLoader().loadAsync('export/robot_mascot.glb');
scene.add(gltf.scene);                                  // metres, faces +Z, feet on y = 0

const mixer = new THREE.AnimationMixer(gltf.scene);
const clip = THREE.AnimationClip.findByName(gltf.animations, 'Wave');
mixer.clipAction(clip).play();                          // Idle, Wave, Explain, Point

gltf.scene.traverse((o) => {                            // expressions: Happy, Talk, Flat
  const i = o.morphTargetDictionary?.Happy;
  if (i !== undefined) o.morphTargetInfluences[i] = 1;
});
// call mixer.update(delta) in your render loop
```

`preview/main.js` is a complete working example of loading, clip cross-fading and expression blending.

---

## 📝 Notes & Known Limitations

- **Draw calls:** the 140 separate parts mean 140 draw calls. For mobile, consider merging parts that share a bone
  and material, or running `gltf-transform optimize --compress meshopt`. Neither has been tested yet.
- **Triangle count:** 144k is above the original 100k target but stays real-time on a laptop GPU. Lower `DETAIL` to trade smoothness for triangles.
- **Hands:** three fingers plus a thumb is a deliberate stylization.
- **Testing scope:** phones and tablets were emulated in headless Chrome only. Safari and Firefox were not tested.
- **Renders:** in the front and low-angle renders the fill light reflects across one eye. This affects the render lighting only, not the asset.

See [`QA_CHECKLIST.md`](QA_CHECKLIST.md) for the full test results and [`docs/README.md`](docs/README.md) for in-depth rig and design notes.

---

## 📜 License

This project is released under the [MIT License](LICENSE). You are free to use, modify and distribute the code,
model and renders, including commercially, as long as the copyright notice is kept.

The vendored Three.js files in `preview/assets/vendor/three/` are © three.js authors and are distributed under their
own [MIT License](preview/assets/vendor/three/LICENSE).

---

## 👤 Author & Contact

<div align="center">

### Abtahi Islam

<a href="https://github.com/Abtahi360"><img src="https://img.shields.io/badge/GitHub-Abtahi360-181717?style=for-the-badge&logo=github&logoColor=white" alt="GitHub: Abtahi360"></a>

If you like this mascot, consider giving the repository a ⭐

</div>

---

<div align="center">
<sub>

© 2026 Abtahi Islam · Released under the <a href="LICENSE">MIT License</a>

</sub>
</div>
