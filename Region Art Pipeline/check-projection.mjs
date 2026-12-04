import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {regionCamera,regionProjection} from '../Prototype/region-projection.mjs';

const output = process.argv[2] ?? './terrain-v2/tile-projection.json';
const camera=JSON.parse(readFileSync(output,'utf8'));
const config=JSON.parse(readFileSync(new URL('./region-art.json',import.meta.url),'utf8'));
assert.equal(camera.pitch, regionCamera.pitch);
assert.equal(camera.yaw, regionCamera.yaw);
const projection=regionProjection(camera.pitch,camera.yaw,config.outputPixels/camera.referenceOrthoWidth);
for (const [index,tile] of [[0,[1,0]],[1,[0,1]]]) {
 const projected=projection.project(...tile);
 for (const [component,value] of projected.entries()) {
  assert.ok(Math.abs(value-camera.pixelsPerTileBasis[index][component])<.02);
 }
}
for (const [x,y] of [[0,0],[1199,1199],[1199,0],[0,1199],[385,600],[600,600]]) {
 const [actualX,actualY]=projection.unproject(...projection.project(x,y));
 assert.ok(Math.hypot(x-actualX,y-actualY)<1e-8);
}
console.log('Blender tile basis agrees within 0.02 px per tile. All six map coordinates round-trip.');
