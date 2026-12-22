import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { PNG } from 'pngjs';
import { createAtomicPackWriter } from '../../../scripts/rigkit/index.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '../../..');
const layersDir = path.join(here, 'layers3');
const target = process.env.OUTO_PACK_TARGET
  ? path.resolve(process.env.OUTO_PACK_TARGET)
  : path.join(root, 'public', 'characters', 'ohto-ai');

const W = 403;
const H = 1183;

const headPivot = [215, 168];
const neckPivot = [215, 178];
const eyeR = [188, 103];
const eyeL = [249, 104];
const mouth = [216, 140];

// z-order bottom -> top. [id, group, cols, rows, pivot, extra]
const parts = [
  ['back_hair', 'hair', 10, 9, [215, 100]],
  ['body_torso', 'body', 10, 14, [215, 340]],
  ['body_inner', 'body', 8, 14, [215, 180]],
  ['arm_base_R', 'body', 6, 12, [140, 200]],
  ['arm_base_L', 'body', 6, 12, [265, 200]],
  ['neck_shadow', 'head', 6, 3, [215, 158]],
  ['leg_R', 'body', 8, 18, [170, 545]],
  ['leg_L', 'body', 8, 18, [270, 545]],
  ['sock_R', 'body', 5, 8, [162, 855]],
  ['sock_L', 'body', 5, 8, [300, 855]],
  ['shoe_R', 'body', 6, 8, [175, 960]],
  ['shoe_L', 'body', 6, 8, [275, 960]],
  ['shorts', 'body', 12, 6, [215, 490]],
  ['arm_R', 'body', 10, 14, [140, 195]],
  ['arm_L', 'body', 10, 14, [265, 195]],
  ['jacket_torso', 'body', 14, 16, [215, 330]],
  ['pocket', 'body', 10, 5, [215, 443]],
  ['hood', 'body', 12, 5, [215, 225]],
  ['hood_strings', 'body', 4, 5, [215, 245]],
  ['strap', 'accessory', 5, 14, [215, 330]],
  ['bag', 'accessory', 4, 6, [315, 412]],
  ['hand_R', 'body', 5, 5, [45, 505]],
  ['hand_L', 'body', 5, 5, [380, 505]],
  ['face_base', 'head', 12, 12, headPivot],
  ['eye_R_sclera', 'face', 6, 5, eyeR],
  ['eye_R_iris', 'face', 5, 5, eyeR, { clipBy: 'eye_R_sclera' }],
  ['eye_L_sclera', 'face', 6, 5, eyeL],
  ['eye_L_iris', 'face', 5, 5, eyeL, { clipBy: 'eye_L_sclera' }],
  ['eye_R_closed', 'face', 6, 4, eyeR],
  ['eye_L_closed', 'face', 6, 4, eyeL],
  ['mouth_cavity', 'face', 5, 3, mouth],
  ['mouth_teeth', 'face', 3, 2, mouth, { clipBy: 'mouth_cavity' }],
  ['mouth_tongue', 'face', 3, 3, mouth, { clipBy: 'mouth_cavity' }],
  ['mouth_lip_open', 'face', 5, 3, mouth],
  ['mouth_pout', 'face', 5, 4, mouth],
  ['mouth_closed', 'face', 5, 2, mouth],
  ['hair_side_R', 'hair', 7, 10, [150, 60]],
  ['hair_side_L', 'hair', 7, 10, [270, 60]],
  ['hair_bangs', 'hair', 12, 11, [215, 30]],
];

const writer = createAtomicPackWriter(target, 'ohto-ai', W, H);
const names = {
  back_hair: ['Back Hair', '后发'],
  body_torso: ['Base Torso (undersuit)', '基础躯干（内衬）'],
  arm_base_R: ['Right Arm Base', '右臂基础'],
  arm_base_L: ['Left Arm Base', '左臂基础'],
  pocket: ['Front Pocket', '前口袋'],
  hood: ['Hood', '兜帽'],
  hood_strings: ['Hood Drawstrings', '帽绳'],
  bag: ['Bag (sash end)', '挎包（带尾）'],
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
  mouth_pout: ['Pout (U/O)', '嘟嘴（U/O）'],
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
const ax = 177, ay = 80, aw = 76, ah = 84;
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
  faceTurn: { chinHeight: 1.0, hairModel: 'analytic', fairOutline: 1 },
  headRange: { x: 0.8, y: 0.8, z: 1 },
  bust: false,
}, path.join(here, 'sanity_composite3.png'));

console.log(`registered ${registered} parts -> ${target}`);
console.log('rig parts:', rig.parts.map((p) => p.id).join(', '));
