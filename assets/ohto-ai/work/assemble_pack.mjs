import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { PNG } from 'pngjs';
import { createAtomicPackWriter } from '../../../scripts/rigkit/index.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '../../..');
const layersDir = path.join(here, 'layers');
const target = path.join(root, 'public', 'characters', 'ohto-ai');

const W = 736;
const H = 1041;

const headPivot = [415, 222];
const neckPivot = [415, 248];
const eyeR = [404, 152];
const eyeL = [443, 171];
const mouth = [413, 193];

// z-order bottom -> top. [id, group, cols, rows, pivot, extra]
const parts = [
  ['back_hair', 'hair', 12, 10, [430, 120]],
  ['body_inner', 'body', 14, 24, [415, 240]],
  ['neck_shadow', 'head', 8, 4, [412, 215]],
  ['leg_R', 'body', 10, 24, [310, 545]],
  ['leg_L', 'body', 10, 24, [420, 545]],
  ['sock_R', 'body', 6, 10, [330, 830]],
  ['sock_L', 'body', 6, 10, [440, 830]],
  ['shoe_R', 'body', 8, 6, [360, 960]],
  ['shoe_L', 'body', 8, 6, [430, 960]],
  ['shorts', 'body', 14, 8, [415, 500]],
  ['arm_R', 'body', 12, 10, [300, 200]],
  ['arm_L', 'body', 12, 10, [466, 268]],
  ['jacket_torso', 'body', 16, 20, [415, 340]],
  ['strap', 'accessory', 6, 14, [420, 340]],
  ['hand_R', 'body', 6, 6, [90, 105]],
  ['hand_L', 'body', 6, 6, [665, 322]],
  ['face_base', 'head', 14, 14, headPivot],
  ['eye_R_sclera', 'face', 8, 4, eyeR],
  ['eye_R_iris', 'face', 6, 6, eyeR, { clipBy: 'eye_R_sclera' }],
  ['eye_L_sclera', 'face', 8, 4, eyeL],
  ['eye_L_iris', 'face', 6, 6, eyeL, { clipBy: 'eye_L_sclera' }],
  ['eye_R_closed', 'face', 8, 4, eyeR],
  ['eye_L_closed', 'face', 8, 4, eyeL],
  ['mouth_cavity', 'face', 6, 4, mouth],
  ['mouth_teeth', 'face', 4, 2, mouth, { clipBy: 'mouth_cavity' }],
  ['mouth_tongue', 'face', 4, 4, mouth, { clipBy: 'mouth_cavity' }],
  ['mouth_lip_open', 'face', 6, 4, mouth],
  ['mouth_closed', 'face', 6, 2, mouth],
  ['hair_side_R', 'hair', 8, 12, [350, 180]],
  ['hair_side_L', 'hair', 8, 12, [495, 180]],
  ['hair_bangs', 'hair', 14, 12, [430, 130]],
];

const writer = createAtomicPackWriter(target, 'ohto-ai', W, H);
const names = {
  back_hair: ['Back Hair', '后发'],
  body_inner: ['Body & Extended Neck', '身体与延伸脖颈'],
  neck_shadow: ['Neck Shadow', '颈部暗影'],
  leg_R: ['Right Leg', '右腿'],
  leg_L: ['Left Leg', '左腿'],
  sock_R: ['Right Sock', '右袜'],
  sock_L: ['Left Sock', '左袜'],
  shoe_R: ['Right Sneaker', '右运动鞋'],
  shoe_L: ['Left Sneaker', '左运动鞋'],
  shorts: ['Blue-white Shorts', '蓝白短裤'],
  arm_R: ['Right Sleeve', '右袖'],
  arm_L: ['Left Sleeve', '左袖'],
  jacket_torso: ['Yellow Hoodie', '黄色连帽衫'],
  strap: ['Blue Shoulder Strap', '蓝色斜挎带'],
  hand_R: ['Right Hand', '右手'],
  hand_L: ['Left Hand', '左手'],
  face_base: ['Face Base', '脸模'],
  eye_R_sclera: ['Right Sclera', '右眼白'],
  eye_R_iris: ['Right Iris (Amber)', '右虹膜（琥珀）'],
  eye_L_sclera: ['Left Sclera', '左眼白'],
  eye_L_iris: ['Left Iris (Blue)', '左虹膜（蓝）'],
  eye_R_closed: ['Right Closed Lid', '右闭眼'],
  eye_L_closed: ['Left Closed Lid', '左闭眼'],
  mouth_cavity: ['Mouth Cavity', '口腔'],
  mouth_teeth: ['Teeth', '牙齿'],
  mouth_tongue: ['Tongue', '舌头'],
  mouth_lip_open: ['Open Lips', '张口唇线'],
  mouth_closed: ['Closed Mouth', '闭嘴线'],
  hair_side_R: ['Right Side Lock', '右侧鬓发'],
  hair_side_L: ['Left Side Lock', '左侧鬓发'],
  hair_bangs: ['Front Bangs', '前刘海'],
};

let registered = 0;
for (const [id, group, cols, rows, pivot, extra = {}] of parts) {
  const file = path.join(layersDir, `${id}.png`);
  if (!fs.existsSync(file)) {
    console.log(`skip ${id} (missing)`);
    continue;
  }
  const png = PNG.sync.read(fs.readFileSync(file));
  const [name, nameZh] = names[id] ?? [id, id];
  writer.registerPart({
    id, name, nameZh, group, png, pivotPx: pivot,
    meshCols: cols, meshRows: rows,
    ...extra,
  });
  registered += 1;
}

const avatarSrc = PNG.sync.read(fs.readFileSync(path.join(layersDir, 'face_base.png')));
const avatar = new PNG({ width: 128, height: 128 });
const ax = 355, ay = 100, aw = 120, ah = 120;
for (let y = 0; y < 128; y += 1) {
  for (let x = 0; x < 128; x += 1) {
    const sx = Math.min(W - 1, ax + Math.floor((x / 128) * aw));
    const sy = Math.min(H - 1, ay + Math.floor((y / 128) * ah));
    const si = (sy * W + sx) * 4;
    const di = (y * 128 + x) * 4;
    avatar.data[di] = avatarSrc.data[si];
    avatar.data[di + 1] = avatarSrc.data[si + 1];
    avatar.data[di + 2] = avatarSrc.data[si + 2];
    avatar.data[di + 3] = avatarSrc.data[si + 3];
  }
}
writer.writeAvatar(avatar);

const rig = writer.commit({
  modelName: 'Ohto Ai - local layer separation',
  version: '0.1.0',
  headPivot,
  neckPivot,
  eyeRCenter: eyeR,
  eyeLCenter: eyeL,
  mouthCenter: mouth,
  bust: false,
}, path.join(here, 'sanity_composite.png'));

console.log(`registered ${registered} parts -> ${target}`);
console.log('rig parts:', rig.parts.map((p) => p.id).join(', '));
