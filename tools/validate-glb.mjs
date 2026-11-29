// Validates a GLB with the Khronos glTF-Validator and prints a short summary.
import { readFile } from 'node:fs/promises';
import validator from 'gltf-validator';

const file = process.argv[2] ?? '../export/robot_mascot.glb';
const data = new Uint8Array(await readFile(file));
const report = await validator.validateBytes(data, { maxIssues: 200 });
const { numErrors, numWarnings, numInfos, numHints, messages } = report.issues;
const info = report.info;
console.log(JSON.stringify({
  file, numErrors, numWarnings, numInfos, numHints,
  totalTriangleCount: info.totalTriangleCount, totalVertexCount: info.totalVertexCount,
  drawCallCount: info.drawCallCount, materialCount: info.materialCount, animationCount: info.animationCount,
  hasMorphTargets: info.hasMorphTargets, hasSkins: info.hasSkins, extensionsUsed: info.extensionsUsed,
}, null, 2));
for (const m of messages.slice(0, 40)) console.log(`[sev ${m.severity}] ${m.code}: ${m.message} @ ${m.pointer ?? ''}`);
process.exit(numErrors ? 1 : 0);
