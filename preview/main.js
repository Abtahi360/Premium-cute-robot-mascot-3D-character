// Robot mascot studio preview: loads the exported GLB (never a stand-in model) and lets you
// inspect it through a full orbit, play its animation clips and preview face expressions.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const MODEL_URL = new URL('../export/robot_mascot.glb', import.meta.url).href;
const MODEL_LABEL = 'export/robot_mascot.glb';
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

const $ = (sel) => document.querySelector(sel);
const stage = $('#stage');
const canvas = $('#view');
const loader = $('#loader');
const loaderFill = $('#loaderFill');
const loaderText = $('#loaderText');
const dock = $('#dock');
const hint = $('#hint');

const qa = { ready: false, errors: [], stats: null };
window.__mascot = qa;

// ------------------------------------------------------------------------------------------
// Renderer, scene, camera
// ------------------------------------------------------------------------------------------
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
} catch (err) {
  showError('webgl', err);
  throw err;
}
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setClearColor(0x000000, 0);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.AgXToneMapping;
renderer.toneMappingExposure = 1.05;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.55;

const camera = new THREE.PerspectiveCamera(30, 1, 0.05, 60);
camera.position.set(0, 0.6, 3);

const controls = new OrbitControls(camera, stage);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
controls.enablePan = false;           // keeps the robot centred so it can never be dragged off-screen
controls.rotateSpeed = 0.8;
controls.zoomSpeed = 0.9;
controls.minPolarAngle = 0.12;        // just short of straight down
controls.maxPolarAngle = 1.70;        // a little below the horizon for low angles, never under the floor
controls.autoRotateSpeed = 1.6;

// Studio lighting: warm key with shadows, cool fill, two rims to separate the ivory shell from the backdrop
const key = new THREE.DirectionalLight(0xfff1e0, 2.3);
key.position.set(-2.2, 3.4, 2.6);
key.castShadow = true;
key.shadow.mapSize.set(2048, 2048);
Object.assign(key.shadow.camera, { left: -0.9, right: 0.9, top: 1.4, bottom: -0.4, near: 0.5, far: 10 });
key.shadow.bias = -0.0004;
key.shadow.normalBias = 0.012;
const fill = new THREE.DirectionalLight(0xdbe8ff, 0.55);
fill.position.set(2.6, 1.2, 2.2);
const rimL = new THREE.DirectionalLight(0xfff6ea, 1.5);
rimL.position.set(-2.0, 2.2, -2.4);
const rimR = new THREE.DirectionalLight(0xe6f0ff, 1.2);
rimR.position.set(2.2, 2.6, -2.0);
scene.add(key, key.target, fill, rimL, rimR, new THREE.HemisphereLight(0xe8eef5, 0x3a4652, 0.35));

// Floor: shadow catcher plus a soft contact pool so the feet feel grounded from every angle
const floor = new THREE.Mesh(new THREE.PlaneGeometry(8, 8), new THREE.ShadowMaterial({ opacity: 0.26 }));
floor.rotation.x = -Math.PI / 2;
floor.receiveShadow = true;
scene.add(floor);
const contact = new THREE.Mesh(new THREE.PlaneGeometry(1.15, 1.15), new THREE.MeshBasicMaterial({
  map: radialTexture(), transparent: true, depthWrite: false, opacity: 0.5, color: 0x0d1318,
}));
contact.rotation.x = -Math.PI / 2;
contact.position.y = 0.002;
scene.add(contact);

function radialTexture() {
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const g = c.getContext('2d');
  const grd = g.createRadialGradient(128, 128, 0, 128, 128, 128);
  grd.addColorStop(0, 'rgba(255,255,255,1)');
  grd.addColorStop(0.35, 'rgba(255,255,255,0.55)');
  grd.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = grd;
  g.fillRect(0, 0, 256, 256);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

// ------------------------------------------------------------------------------------------
// Camera framing + view presets
// ------------------------------------------------------------------------------------------
const view = { target: new THREE.Vector3(0, 0.52, 0), radius: 2.6, minR: 1.1, maxR: 5 };
const PRESETS = {
  home: { theta: -0.52, phi: 1.40 },
  front: { theta: 0, phi: 1.45 },
  side: { theta: Math.PI / 2, phi: 1.45 },
  back: { theta: Math.PI, phi: 1.45 },
};
let tween = null;

function fitToModel(box) {
  const size = box.getSize(new THREE.Vector3());
  const center = box.getCenter(new THREE.Vector3());
  view.target.set(0, center.y - size.y * (camera.aspect < 0.8 ? 0.12 : 0.03), 0);
  const vfov = THREE.MathUtils.degToRad(camera.fov);
  const hfov = 2 * Math.atan(Math.tan(vfov / 2) * camera.aspect);
  const fitH = (size.y / 2) / Math.tan(vfov / 2);
  const fitW = (Math.max(size.x, size.z) / 2) / Math.tan(hfov / 2);
  // portrait screens also lose the bottom of the frame to the wrapped control dock
  const portrait = camera.aspect < 0.8 ? 1.16 : 1;
  view.radius = (Math.max(fitH, fitW) * 1.32 + size.z / 2) * portrait;
  view.minR = view.radius * 0.42;
  view.maxR = view.radius * 1.9;
  controls.minDistance = view.minR;
  controls.maxDistance = view.maxR;
  controls.target.copy(view.target);
}

function currentSpherical() {
  return new THREE.Spherical().setFromVector3(camera.position.clone().sub(controls.target));
}

function moveCamera({ theta, phi, radius }, duration = 700) {
  const from = currentSpherical();
  const to = { theta: theta ?? from.theta, phi: phi ?? from.phi, radius: radius ?? from.radius };
  // take the short way round
  let dTheta = to.theta - from.theta;
  dTheta = Math.atan2(Math.sin(dTheta), Math.cos(dTheta));
  tween = {
    t0: performance.now(), duration: reducedMotion ? 0 : duration,
    from: { theta: from.theta, phi: from.phi, radius: from.radius },
    delta: { theta: dTheta, phi: to.phi - from.phi, radius: to.radius - from.radius },
  };
}

function stepTween(now) {
  if (!tween) return;
  const k = tween.duration ? Math.min(1, (now - tween.t0) / tween.duration) : 1;
  const e = k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
  const s = new THREE.Spherical(
    tween.from.radius + tween.delta.radius * e,
    THREE.MathUtils.clamp(tween.from.phi + tween.delta.phi * e, controls.minPolarAngle, controls.maxPolarAngle),
    tween.from.theta + tween.delta.theta * e,
  );
  camera.position.copy(controls.target).add(new THREE.Vector3().setFromSpherical(s));
  camera.lookAt(controls.target);
  if (k >= 1) tween = null;
}

function resetView() {
  moveCamera({ ...PRESETS.home, radius: view.radius });
}

// ------------------------------------------------------------------------------------------
// Model, animation, expressions
// ------------------------------------------------------------------------------------------
let model = null;
let mixer = null;
const actions = {};
let current = null;
const morphMeshes = [];
const FACES = {
  default: { Happy: 0, Talk: 0, Flat: 0 },
  happy: { Happy: 1, Talk: 0, Flat: 0 },
  speaking: { Happy: 0, Talk: 'talk', Flat: 0 },
  thinking: { Happy: 0, Talk: 0, Flat: 1 },
};
let face = 'default';

function loadModel() {
  hideError();
  loader.classList.remove('is-done');
  setProgress(0);
  if (location.protocol === 'file:') {
    showError('file');
    return;
  }
  const gltfLoader = new GLTFLoader();
  let bytesTotal = 0;
  gltfLoader.load(
    MODEL_URL,
    (gltf) => onLoaded(gltf, bytesTotal),
    (evt) => {
      if (evt.lengthComputable) {
        bytesTotal = evt.total;
        setProgress(evt.loaded / evt.total);
      }
    },
    (err) => showError('load', err),
  );
}

function setProgress(f) {
  const pct = Math.round(f * 100);
  loaderFill.style.width = `${pct}%`;
  loaderText.textContent = pct > 0 ? `Loading the model (${pct}%)` : 'Loading the model';
}

function onLoaded(gltf, bytesTotal) {
  if (model) scene.remove(model);
  model = gltf.scene;
  morphMeshes.length = 0;
  let triangles = 0;
  let meshes = 0;
  let bones = 0;
  const materials = new Set();
  model.traverse((o) => {
    if (o.isBone) bones++;
    if (!o.isMesh) return;
    meshes++;
    const g = o.geometry;
    triangles += (g.index ? g.index.count : g.attributes.position.count) / 3;
    materials.add(o.material);
    const isFace = o.name.startsWith('Face_');
    o.castShadow = !isFace;
    o.receiveShadow = !isFace;
    if (o.morphTargetDictionary && Object.keys(o.morphTargetDictionary).length) morphMeshes.push(o);
  });
  scene.add(model);

  const box = new THREE.Box3().setFromObject(model);
  fitToModel(box);
  const s = { ...PRESETS.home, radius: view.radius };
  camera.position.copy(view.target).add(new THREE.Vector3().setFromSpherical(new THREE.Spherical(s.radius, s.phi, s.theta)));
  controls.update();

  mixer = new THREE.AnimationMixer(model);
  for (const clip of gltf.animations) {
    const a = mixer.clipAction(clip);
    if (clip.name !== 'Idle') {
      a.setLoop(THREE.LoopOnce, 1);
      a.clampWhenFinished = true;
    }
    actions[clip.name] = a;
  }
  mixer.addEventListener('finished', (e) => {
    if (e.action === current && current !== actions.Idle) playClip('Idle');
  });
  if (actions.Idle) {
    current = actions.Idle;
    actions.Idle.play();
    actions.Idle.paused = reducedMotion;
  }

  const size = box.getSize(new THREE.Vector3());
  qa.stats = {
    triangles: Math.round(triangles), meshes, bones, materials: materials.size,
    clips: gltf.animations.map((c) => c.name), bytes: bytesTotal,
    height: +size.y.toFixed(3), morphTargets: [...new Set(morphMeshes.flatMap((m) => Object.keys(m.morphTargetDictionary)))],
  };
  renderStats(qa.stats);

  loader.classList.add('is-done');
  dock.removeAttribute('inert');
  hint.classList.add('is-visible');
  setTimeout(() => hint.classList.remove('is-visible'), 6000);
  qa.ready = true;
}

function renderStats(st) {
  const fmt = new Intl.NumberFormat('en');
  const set = (k, v) => { document.querySelector(`[data-stat="${k}"]`).textContent = v; };
  set('triangles', fmt.format(st.triangles));
  set('meshes', fmt.format(st.meshes));
  set('materials', st.materials);
  set('bones', st.bones);
  set('clips', st.clips.join(', '));
  set('size', st.bytes ? `${(st.bytes / 1048576).toFixed(2)} MB` : 'unknown');
  set('height', `${st.height.toFixed(2)} m`);
}

function playClip(name) {
  const next = actions[name];
  if (!next) return;
  if (next === current && name === 'Idle') {
    next.paused = false;
    updateClipButtons(name);
    return;
  }
  next.reset();
  next.paused = false;
  next.setEffectiveWeight(1);
  next.play();
  if (current && current !== next) next.crossFadeFrom(current, 0.35, false);
  current = next;
  updateClipButtons(name);
}

function updateClipButtons(name) {
  document.querySelectorAll('[data-clip]').forEach((b) => {
    const on = b.dataset.clip === name;
    b.setAttribute('aria-pressed', String(on));
    b.classList.toggle('is-playing', on && name !== 'Idle');
  });
}

function setFace(name) {
  face = name;
  document.querySelectorAll('[data-face]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.face === name)));
}

function stepFace(dt, t) {
  const targets = FACES[face];
  const k = 1 - Math.exp(-dt * 12);
  for (const m of morphMeshes) {
    for (const [morph, idx] of Object.entries(m.morphTargetDictionary)) {
      let goal = targets[morph] ?? 0;
      if (goal === 'talk') goal = reducedMotion ? 0.6 : 0.2 + 0.65 * Math.abs(Math.sin(t * 8.5));
      m.morphTargetInfluences[idx] += (goal - m.morphTargetInfluences[idx]) * k;
    }
  }
}

// ------------------------------------------------------------------------------------------
// Errors
// ------------------------------------------------------------------------------------------
function showError(kind, err) {
  qa.errors.push(String(err?.message ?? kind));
  loader.classList.add('is-done');
  const text = $('#errorText');
  const steps = $('#errorSteps');
  steps.innerHTML = '';
  const add = (html) => { const li = document.createElement('li'); li.innerHTML = html; steps.append(li); };
  if (kind === 'file') {
    text.textContent = 'This page was opened straight from disk, and browsers block model requests from file:// pages.';
    add('Open a terminal in the <code>robot-mascot-studio</code> folder.');
    add('Run <code>node serve.mjs</code>.');
    add('Open <code>http://127.0.0.1:5174/preview/</code>.');
  } else if (kind === 'webgl') {
    text.textContent = 'This browser could not start WebGL, which the 3D view needs.';
    add('Turn on hardware acceleration in the browser settings.');
    add('Try a current version of Chrome, Edge, Firefox or Safari.');
  } else {
    const status = err?.response?.status ?? (String(err?.message).match(/\b(\d{3})\b/) || [])[1];
    text.textContent = status === '404' || status === 404
      ? `${MODEL_LABEL} was not found on the preview server.`
      : `${MODEL_LABEL} could not be read: ${err?.message ?? 'unknown error'}.`;
    add('Check that <code>export/robot_mascot.glb</code> exists. If it doesn’t, rebuild it with <code>blender -b -P scripts/build_character.py</code>.');
    add('Serve the folder with <code>node serve.mjs</code> rather than another static server, so the paths match.');
  }
  $('#error').hidden = false;
  $('#retry').hidden = kind === 'webgl';
}

function hideError() { $('#error').hidden = true; }

// ------------------------------------------------------------------------------------------
// UI wiring
// ------------------------------------------------------------------------------------------
document.querySelectorAll('[data-clip]').forEach((b) => b.addEventListener('click', () => playClip(b.dataset.clip)));
document.querySelectorAll('[data-face]').forEach((b) => b.addEventListener('click', () => setFace(b.dataset.face)));
document.querySelectorAll('[data-view]').forEach((b) => b.addEventListener('click', () => moveCamera({ ...PRESETS[b.dataset.view] })));
$('#reset').addEventListener('click', resetView);
const turnBtn = $('#turntable');
function setTurntable(on) {
  controls.autoRotate = on;
  turnBtn.setAttribute('aria-pressed', String(on));
}
turnBtn.addEventListener('click', () => setTurntable(!controls.autoRotate));
$('#retry').addEventListener('click', loadModel);

const detailsToggle = $('#detailsToggle');
detailsToggle.addEventListener('click', () => {
  const open = detailsToggle.getAttribute('aria-expanded') !== 'true';
  detailsToggle.setAttribute('aria-expanded', String(open));
  $('#details').hidden = !open;
});

controls.addEventListener('start', () => {
  tween = null;
  hint.classList.remove('is-visible');
});

stage.addEventListener('keydown', (e) => {
  if (!model) return;
  const s = currentSpherical();
  const step = THREE.MathUtils.degToRad(15);
  const map = {
    ArrowLeft: () => moveCamera({ theta: s.theta - step }, 260),
    ArrowRight: () => moveCamera({ theta: s.theta + step }, 260),
    ArrowUp: () => moveCamera({ phi: s.phi - step / 1.5 }, 260),
    ArrowDown: () => moveCamera({ phi: s.phi + step / 1.5 }, 260),
    '+': () => moveCamera({ radius: Math.max(view.minR, s.radius * 0.86) }, 220),
    '=': () => moveCamera({ radius: Math.max(view.minR, s.radius * 0.86) }, 220),
    '-': () => moveCamera({ radius: Math.min(view.maxR, s.radius * 1.16) }, 220),
    r: resetView, R: resetView,
    t: () => setTurntable(!controls.autoRotate), T: () => setTurntable(!controls.autoRotate),
  };
  if (map[e.key]) {
    e.preventDefault();
    map[e.key]();
  }
});

// keep the canvas matched to its box at any viewport size
function resize() {
  const { clientWidth: w, clientHeight: h } = stage;
  if (!w || !h) return;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
new ResizeObserver(resize).observe(stage);
resize();

// expose a few hooks for automated QA
Object.assign(qa, {
  playClip, setFace, resetView, setTurntable,
  setView: (name) => moveCamera({ ...PRESETS[name] }, 0),
  orbitTo: (thetaDeg, phiDeg) => moveCamera({ theta: THREE.MathUtils.degToRad(thetaDeg), phi: THREE.MathUtils.degToRad(phiDeg) }, 0),
  camera: () => ({ ...currentSpherical(), target: controls.target.toArray() }),
  current: () => (current ? current.getClip().name : null),
});

// ------------------------------------------------------------------------------------------
// Loop
// ------------------------------------------------------------------------------------------
const clock = new THREE.Clock();
renderer.setAnimationLoop((now) => {
  const dt = Math.min(clock.getDelta(), 0.05);
  stepTween(performance.now());
  if (!tween) controls.update(dt);
  if (mixer) mixer.update(dt);
  stepFace(dt, clock.elapsedTime);
  renderer.render(scene, camera);
});

loadModel();
