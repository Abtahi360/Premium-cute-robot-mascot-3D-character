// Copies the exact Three.js modules the preview needs into preview/assets/vendor (offline, no CDN).
import { cp, mkdir, readFile } from 'node:fs/promises';
import { dirname, join } from 'node:path';

const src = 'node_modules/three';
const dst = '../preview/assets/vendor/three';
const files = [
  'build/three.module.min.js',
  'examples/jsm/loaders/GLTFLoader.js',
  'examples/jsm/utils/BufferGeometryUtils.js',
  'examples/jsm/controls/OrbitControls.js',
  'examples/jsm/environments/RoomEnvironment.js',
  'LICENSE',
];
for (const f of files) {
  await mkdir(dirname(join(dst, f)), { recursive: true });
  await cp(join(src, f), join(dst, f));
}
const { version } = JSON.parse(await readFile(join(src, 'package.json'), 'utf8'));
console.log(`vendored three@${version}:`, files.length, 'files');
