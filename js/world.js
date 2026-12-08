// Builds every location out of simple shapes: the house (two floors), the market, the car, the office.
import { THREE, scene, makeArea, collider } from './engine.js';

const mats = new Map();
export function mat(color, o = {}) {
  const key = color + JSON.stringify(o);
  if (!mats.has(key)) mats.set(key, new THREE.MeshStandardMaterial({ color, roughness: 0.92, metalness: 0, ...o }));
  return mats.get(key);
}
const boxGeo = new THREE.BoxGeometry(1, 1, 1);
export function box(parent, w, h, d, x, y, z, m) {
  const b = new THREE.Mesh(boxGeo, typeof m === 'number' ? mat(m) : m);
  b.scale.set(w, h, d); b.position.set(x, y, z); parent.add(b); return b;
}
function hot(parent, x, y, z, w = 0.6, h = 0.6, d = 0.6) {
  const b = new THREE.Mesh(boxGeo, new THREE.MeshBasicMaterial({ visible: false }));
  b.scale.set(w, h, d); b.position.set(x, y, z); parent.add(b); return b;
}
const H = 2.6, T = 0.12;
const WALL = 0xcfc8ba, FLOOR = 0x6b5a48, CEIL = 0xd8d4cc, TRIM = 0x3a3530;
function wallX(a, z, x1, x2, color = WALL, solid = true) { box(a.group, x2 - x1, H, T, (x1 + x2) / 2, H / 2, z, color); if (solid) collider(a, x1, z - T / 2, x2, z + T / 2); }
function wallZ(a, x, z1, z2, color = WALL, solid = true) { box(a.group, T, H, z2 - z1, x, H / 2, (z1 + z2) / 2, color); if (solid) collider(a, x - T / 2, z1, x + T / 2, z2); }
function lintelX(a, z, x1, x2) { box(a.group, x2 - x1, H - 2.08, T, (x1 + x2) / 2, 2.08 + (H - 2.08) / 2, z, WALL); }
function lintelZ(a, x, z1, z2) { box(a.group, T, H - 2.08, z2 - z1, x, 2.08 + (H - 2.08) / 2, (z1 + z2) / 2, WALL); }
function slab(a, x1, z1, x2, z2, y, color) { return box(a.group, x2 - x1, 0.06, z2 - z1, (x1 + x2) / 2, y, (z1 + z2) / 2, color); }

export const lamps = [];   // {light, base, night, bulb}
export const windows = []; // emissive panes
function lamp(a, x, y, z, base, { night = true, dist = 9, shade = true } = {}) {
  const light = new THREE.PointLight(0xffd2a0, base, dist, 1.6); light.position.set(x, y, z); a.group.add(light);
  let bulb = null;
  if (shade) { bulb = new THREE.Mesh(new THREE.SphereGeometry(0.09, 10, 8), new THREE.MeshBasicMaterial({ color: 0xffe2b8 })); bulb.position.set(x, y + 0.02, z); a.group.add(bulb);
    box(a.group, 0.015, H - y - 0.1, 0.015, x, (H + y) / 2 + 0.05, z, TRIM); }
  const L = { light, base, night, bulb, on: true }; lamps.push(L); return L;
}
function windowPane(a, x, y, z, w, h, axis) {
  const m = new THREE.MeshBasicMaterial({ color: 0xaab4bd });
  const p = new THREE.Mesh(boxGeo, m);
  if (axis === 'x') p.scale.set(w, h, 0.03); else p.scale.set(0.03, h, w);
  p.position.set(x, y, z); a.group.add(p);
  // frame
  const f = (sx, sy, sz, px, py, pz) => box(a.group, sx, sy, sz, px, py, pz, 0xe9e6df);
  if (axis === 'x') { f(w + 0.1, 0.06, 0.06, x, y + h / 2, z); f(w + 0.1, 0.06, 0.06, x, y - h / 2, z); f(0.05, h, 0.06, x, y, z); f(0.06, h, 0.06, x - w / 2, y, z); f(0.06, h, 0.06, x + w / 2, y, z); }
  else { f(0.06, 0.06, w + 0.1, x, y + h / 2, z); f(0.06, 0.06, w + 0.1, x, y - h / 2, z); f(0.06, h, 0.05, x, y, z); f(0.06, h, 0.06, x, y, z - w / 2); f(0.06, h, 0.06, x, y, z + w / 2); }
  const light = new THREE.PointLight(0xc4d0de, 1, 8, 1.4);
  light.position.set(x + (axis === 'z' ? (x > 5 ? -0.5 : 0.5) : 0), y, z + (axis === 'x' ? (z > 4 ? -0.5 : 0.5) : 0)); a.group.add(light);
  windows.push({ m, light }); return p;
}

// ---------- people ----------
export function figure({ h = 1.7, coat = 0x4c5560, legs = 0x2c2f36, skin = 0xd6b79c, hair = 0x3b2a20, long = false, eyes = false } = {}) {
  const g = new THREE.Group();
  const legL = h * 0.46, torsoL = h * 0.34, headR = h * (h < 1.4 ? 0.088 : 0.068), w = h * 0.105;
  const hips = new THREE.Group(); hips.position.y = legL; g.add(hips);
  const legGeo = new THREE.CapsuleGeometry(w * 0.48, legL - w, 4, 8);
  g.userData.legs = [-1, 1].map(s => {
    const p = new THREE.Group(); p.position.set(s * w * 0.55, 0, 0); hips.add(p);
    const m = new THREE.Mesh(legGeo, mat(legs)); m.position.y = -legL / 2; p.add(m); return p;
  });
  const torso = new THREE.Mesh(new THREE.CapsuleGeometry(w * 1.05, torsoL - w, 4, 10), mat(coat));
  torso.position.y = torsoL / 2 + w * 0.3; torso.scale.z = 0.72; hips.add(torso);
  const armGeo = new THREE.CapsuleGeometry(w * 0.36, torsoL * 0.85, 4, 8);
  g.userData.arms = [-1, 1].map(s => {
    const p = new THREE.Group(); p.position.set(s * w * 1.35, torsoL + w * 0.1, 0); hips.add(p);
    const m = new THREE.Mesh(armGeo, mat(coat)); m.position.y = -torsoL * 0.45; p.add(m); p.rotation.z = s * 0.07; return p;
  });
  const head = new THREE.Group(); head.position.y = torsoL + w * 0.75 + headR; hips.add(head);
  head.add(new THREE.Mesh(new THREE.SphereGeometry(headR, 14, 12), mat(skin)));
  const hairM = new THREE.Mesh(new THREE.SphereGeometry(headR * 1.07, 14, 12, 0, Math.PI * 2, 0, Math.PI * 0.46), mat(hair));
  hairM.rotation.x = -0.42; head.add(hairM);
  if (long) { const back = new THREE.Mesh(new THREE.CapsuleGeometry(headR * 0.8, headR * 1.5, 4, 8), mat(hair)); back.position.set(0, -headR * 0.75, -headR * 0.5); back.scale.z = 0.5; head.add(back); }
  if (eyes) {
    const em = new THREE.MeshBasicMaterial({ color: 0x1c1a18 });
    [-1, 1].forEach(s => { const e = new THREE.Mesh(new THREE.SphereGeometry(headR * 0.11, 6, 6), em); e.position.set(s * headR * 0.36, headR * 0.08, headR * 0.93); head.add(e); });
    g.userData.eyeMat = em;
  }
  g.userData.head = head; g.userData.hips = hips; g.userData.legL = legL; g.userData.h = h;
  return g;
}
export function pose(fig, kind) {
  const u = fig.userData;
  u.legs.forEach(l => (l.rotation.x = 0)); u.arms.forEach((a, i) => { a.rotation.x = 0; a.rotation.z = (i ? 1 : -1) * 0.07; });
  fig.rotation.x = 0; fig.rotation.z = 0; u.hips.position.y = u.legL; u.head.rotation.set(0, 0, 0);
  if (kind === 'sit') { u.legs.forEach(l => (l.rotation.x = -Math.PI / 2)); u.hips.position.y = 0.47; u.arms.forEach(a => (a.rotation.x = -0.9)); }
  if (kind === 'sitlow') { u.legs.forEach(l => (l.rotation.x = -Math.PI / 2)); u.hips.position.y = 0.44; }
  if (kind === 'lie') { fig.rotation.x = -Math.PI / 2; }
  if (kind === 'sleeves') { u.arms.forEach((a, i) => { a.rotation.x = -0.5; a.rotation.z = (i ? -1 : 1) * 0.35; }); }
}
export function place(fig, area, x, z, faceDeg = 0, y = 0) {
  area.group.add(fig); fig.position.set(x, y, z); fig.rotation.y = faceDeg * Math.PI / 180; fig.visible = true;
}
export function faceTo(fig, x, z) { fig.rotation.y = Math.atan2(x - fig.position.x, z - fig.position.z); }

// ---------- furniture bits ----------
function table(a, x, z, w, d, h = 0.74, color = 0x7a6248, solid = true) {
  box(a.group, w, 0.05, d, x, h, z, color);
  [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(([sx, sz]) => box(a.group, 0.06, h, 0.06, x + sx * (w / 2 - 0.06), h / 2, z + sz * (d / 2 - 0.06), color));
  if (solid) collider(a, x - w / 2, z - d / 2, x + w / 2, z + d / 2);
}
function chair(a, x, z, faceDeg, color = 0x5a4836) {
  const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = faceDeg * Math.PI / 180; a.group.add(g);
  box(g, 0.42, 0.04, 0.42, 0, 0.45, 0, color); box(g, 0.42, 0.5, 0.04, 0, 0.72, -0.2, color);
  [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(([sx, sz]) => box(g, 0.04, 0.45, 0.04, sx * 0.18, 0.225, sz * 0.18, color));
  return g;
}
function bed(a, x1, z1, x2, z2, headAt, cover = 0x7e8794) { // headAt: '+x' | '-x'
  const cx = (x1 + x2) / 2, cz = (z1 + z2) / 2, w = x2 - x1, d = z2 - z1;
  box(a.group, w, 0.3, d, cx, 0.2, cz, 0x4a3f36);
  const cov = box(a.group, w - 0.04, 0.14, d - 0.04, cx, 0.42, cz, cover);
  const hx = headAt === '+x' ? x2 : x1, s = headAt === '+x' ? -1 : 1;
  box(a.group, 0.08, 0.9, d, hx - s * 0.02, 0.45, cz, 0x4a3f36);
  collider(a, x1, z1, x2, z2);
  return { cov, pillow: (pz, pw = 0.6) => box(a.group, 0.36, 0.1, pw, hx + s * 0.3, 0.52, pz, 0xe4e0d8) };
}

// =====================================================================
export function buildWorld() {
  const W = {};
  const hemi = new THREE.HemisphereLight(0xbcc6d2, 0x4a4238, 0.5); scene.add(hemi); W.hemi = hemi;

  // ------------------------------------------------ ground floor
  const G = makeArea('ground', 0); W.ground = G;
  slab(G, 0, 0, 10, 8, -0.03, FLOOR);
  slab(G, 3, 0, 10, 8, H + 0.03, CEIL); slab(G, 0, 0, 3, 3.4, H + 0.03, CEIL); slab(G, 1.15, 3.4, 3, 8, H + 0.03, CEIL);
  slab(G, 3, 4, 10, 8, -0.02, 0x8a8478).scale.y = 0.07; // kitchen tiles
  wallX(G, 0, 0, 10); wallX(G, 8, 0, 10); wallZ(G, 0, 0, 8); wallZ(G, 10, 0, 8);
  wallZ(G, 3, 0, 1); wallZ(G, 3, 2.2, 5); wallZ(G, 3, 6.2, 8); lintelZ(G, 3, 1, 2.2); lintelZ(G, 3, 5, 6.2);
  wallX(G, 4, 3, 6); wallX(G, 4, 7.5, 10); lintelX(G, 4, 6, 7.5);
  // front door + mat
  box(G.group, 0.95, 2.05, 0.06, 1.5, 1.025, 0.1, 0x33413a); box(G.group, 0.26, 0.04, 0.02, 1.5, 0.95, 0.14, 0xb09a5a);
  box(G.group, 0.8, 0.02, 0.5, 1.5, 0.01, 0.55, 0x4a4032);
  box(G.group, 0.05, 1.7, 0.05, 2.75, 0.85, 0.3, TRIM); box(G.group, 0.5, 0.05, 0.05, 2.75, 1.7, 0.3, TRIM); // coat stand
  box(G.group, 0.3, 0.8, 0.12, 2.6, 1.2, 0.32, 0x57524a); box(G.group, 0.22, 0.5, 0.1, 2.88, 1.3, 0.32, 0xd9b23a); // coats: one small and yellow
  windowPane(G, 1.5, 2.33, 0.07, 0.9, 0.34, 'x');
  // stairs (decorative; you go up with a prompt)
  for (let i = 0; i < 13; i++) box(G.group, 1.05, 0.2 * (i + 1), 0.31, 0.6, 0.1 * (i + 1), 3.6 + i * 0.31 + 0.15, 0x7a6a58);
  box(G.group, 0.05, 0.06, 4.7, 1.14, 2.2, 5.55, TRIM).rotation.x = -0.575;
  collider(G, 0, 3.45, 1.18, 8);
  W.stairsUp = hot(G.group, 0.6, 0.9, 3.5, 1.1, 1.8, 0.5);
  // kitchen
  box(G.group, 4.6, 0.9, 0.62, 7.2, 0.45, 7.63, 0x8c8f8a); box(G.group, 4.64, 0.04, 0.66, 7.2, 0.92, 7.63, 0x2f3134); collider(G, 4.9, 7.3, 9.5, 8);
  box(G.group, 4.6, 0.7, 0.34, 7.2, 2.0, 7.77, 0x8c8f8a);
  box(G.group, 0.6, 0.02, 0.5, 5.9, 0.95, 7.62, 0x151617); // hob
  W.pan = new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.13, 0.06, 16), mat(0x26282b)); W.pan.position.set(5.9, 0.99, 7.6); G.group.add(W.pan);
  box(G.group, 0.25, 0.03, 0.03, 6.17, 1.0, 7.6, 0x26282b);
  W.panHot = hot(G.group, 5.9, 1.05, 7.6, 0.7, 0.5, 0.6);
  box(G.group, 0.62, 0.03, 0.44, 8.2, 0.935, 7.62, 0xb9bcbf); box(G.group, 0.5, 0.02, 0.32, 8.2, 0.9, 7.62, 0x70757a); // sink
  box(G.group, 0.03, 0.26, 0.03, 8.2, 1.07, 7.86, 0xc9ccd0); box(G.group, 0.03, 0.03, 0.16, 8.2, 1.2, 7.79, 0xc9ccd0);
  W.sinkHot = hot(G.group, 8.2, 1.05, 7.6, 0.8, 0.6, 0.6);
  W.drawerHot = hot(G.group, 7.0, 0.75, 7.36, 0.6, 0.3, 0.2); box(G.group, 0.5, 0.16, 0.02, 7.0, 0.74, 7.315, 0x7c7f7a); box(G.group, 0.12, 0.02, 0.03, 7.0, 0.74, 7.3, 0x2f3134);
  W.ash = box(G.group, 0.2, 0.012, 0.14, 8.2, 0.915, 7.62, 0x18181a); W.ash.visible = false;
  W.flame = new THREE.Mesh(new THREE.ConeGeometry(0.07, 0.24, 8), new THREE.MeshBasicMaterial({ color: 0xffa040 })); W.flame.position.set(8.2, 1.05, 7.62); W.flame.visible = false; G.group.add(W.flame);
  W.flameLight = new THREE.PointLight(0xff8a30, 0, 4, 1.5); W.flameLight.position.set(8.2, 1.15, 7.5); G.group.add(W.flameLight);
  windowPane(G, 9.93, 1.55, 6, 1.5, 1.1, 'z');
  table(G, 6.5, 5.8, 1.5, 0.9);
  chair(G, 6.5, 5.12, 0); chair(G, 6.5, 6.48, 180); chair(G, 7.5, 5.8, -90);
  W.plates = [[6.5, 5.52], [6.5, 6.08], [7.0, 5.8]].map(([x, z]) => {
    const p = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.09, 0.02, 18), mat(0xeeeae2)); p.position.set(x, 0.785, z); G.group.add(p); p.visible = false; return p;
  });
  W.food = W.plates.map(p => { const f = new THREE.Mesh(new THREE.SphereGeometry(0.07, 8, 6), mat(0x7a6a55)); f.scale.y = 0.35; f.position.copy(p.position).y += 0.02; G.group.add(f); f.visible = false; return f; });
  W.fork = box(G.group, 0.015, 0.008, 0.16, 6.66, 0.778, 5.52, 0xc8cace); W.fork.visible = false;
  W.girlPlateHot = hot(G.group, 6.5, 0.85, 5.52, 0.4, 0.3, 0.4);
  W.tableHot = hot(G.group, 6.5, 0.85, 5.8, 1.5, 0.35, 0.9);
  W.seatHot = hot(G.group, 6.5, 0.7, 6.48, 0.6, 1.0, 0.6);
  W.drawing = box(G.group, 0.3, 0.006, 0.21, 6.5, 0.772, 5.5, 0xf2efe6); W.drawing.visible = false;
  W.kitchenLamp = lamp(G, 6.5, 1.75, 5.8, 9);
  // living room
  box(G.group, 2.2, 0.42, 0.9, 7.1, 0.21, 0.6, 0x5d6b66); box(G.group, 2.2, 0.5, 0.22, 7.1, 0.6, 0.24, 0x5d6b66);
  box(G.group, 0.2, 0.3, 0.9, 6.1, 0.5, 0.6, 0x5d6b66); box(G.group, 0.2, 0.3, 0.9, 8.1, 0.5, 0.6, 0x5d6b66); collider(G, 6, 0, 8.2, 1.05);
  W.blanket = box(G.group, 1.6, 0.1, 0.6, 7.1, 0.47, 0.62, 0x8a8f9c); W.blanket.visible = false;
  table(G, 7.1, 1.95, 1.0, 0.5, 0.4, 0x4d4036);
  box(G.group, 0.8, 0.42, 0.8, 9.2, 0.21, 2.6, 0x7a5c48); box(G.group, 0.2, 0.55, 0.8, 9.6, 0.6, 2.6, 0x7a5c48); collider(G, 8.8, 2.2, 9.9, 3);
  box(G.group, 0.34, 1.9, 1.6, 3.3, 0.95, 3.0, 0x4d4036); collider(G, 3, 2.2, 3.5, 3.9);
  for (let i = 0; i < 4; i++) box(G.group, 0.2, 0.26, 1.4, 3.42, 0.38 + i * 0.44, 3.0, [0x6f5a4a, 0x5a6a70, 0x7a6f58, 0x504a58][i]);
  windowPane(G, 7.1, 1.6, 0.07, 1.8, 1.1, 'x');
  W.livingLamp = lamp(G, 9.4, 1.45, 0.6, 5, { shade: false }); box(G.group, 0.04, 1.3, 0.04, 9.4, 0.65, 0.6, TRIM);
  { const s = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.2, 0.26, 12, 1, true), new THREE.MeshBasicMaterial({ color: 0xe8cfa0, side: THREE.DoubleSide })); s.position.set(9.4, 1.42, 0.6); G.group.add(s); W.livingLamp.bulb = s; }
  W.hallLamp = lamp(G, 1.7, 2.1, 2.6, 6);
  W.toyBox = box(G.group, 0.5, 0.3, 0.36, 5.2, 0.15, 2.9, 0x8a6f4a);
  W.envelope = box(G.group, 0.23, 0.012, 0.16, 1.45, 0.03, 0.6, 0xf1efe8); W.envelope.rotation.y = 0.3; W.envelope.visible = false;
  box(G.group, 0.09, 0.07, 0.22, 2.55, 0.035, 0.45, 0x7a3a2e); box(G.group, 0.09, 0.07, 0.22, 2.68, 0.035, 0.45, 0x7a3a2e);
  W.shoesHot = hot(G.group, 2.62, 0.15, 0.45, 0.5, 0.4, 0.5);
  W.drawingHot = hot(G.group, 6.5, 0.85, 5.5, 0.45, 0.3, 0.35);
  // box of missing-child flyers in the hall, height marks on the kitchen doorframe, album, phone
  box(G.group, 0.5, 0.3, 0.36, 2.68, 0.15, 3.3, 0x9a8055); box(G.group, 0.44, 0.02, 0.3, 2.68, 0.305, 3.3, 0xf1efe8); collider(G, 2.4, 3.1, 2.94, 3.5);
  W.flyersHot = hot(G.group, 2.68, 0.35, 3.3, 0.6, 0.6, 0.5);
  [0.82, 0.9, 0.98, 1.06, 1.22].forEach((y, i) => box(G.group, 0.02, 0.006, i === 4 ? 0.12 : 0.08, 2.93, y, 4.9, 0x3a3530));
  W.marksHot = hot(G.group, 2.9, 1.05, 4.9, 0.2, 0.7, 0.3);
  box(G.group, 0.34, 0.05, 0.26, 7.25, 0.45, 1.95, 0x5a2f2a); W.albumHot = hot(G.group, 7.25, 0.5, 1.95, 0.45, 0.3, 0.4);
  W.phone = box(G.group, 0.075, 0.012, 0.15, 7.7, 0.946, 7.5, 0x101114); W.phoneHot = hot(G.group, 7.7, 1.0, 7.5, 0.4, 0.4, 0.5);
  W.envelopeHot = hot(G.group, 1.45, 0.2, 0.6, 0.6, 0.5, 0.6);

  // ------------------------------------------------ upstairs
  const U = makeArea('up', 100); W.up = U;
  slab(U, 0, 0, 10, 8, -0.03, 0x74624f); slab(U, 0, 0, 10, 8, H + 0.03, CEIL);
  slab(U, 5, 0, 10, 3, -0.02, 0x8a7f86).scale.y = 0.07; // her rug-coloured floor
  wallX(U, 0, 0, 10); wallX(U, 8, 0, 10); wallZ(U, 0, 0, 8); wallZ(U, 10, 0, 8);
  wallX(U, 3, 0, 3); wallX(U, 3, 4, 6); wallX(U, 3, 7, 10); lintelX(U, 3, 3, 4); lintelX(U, 3, 6, 7);
  wallX(U, 5, 0, 6); wallX(U, 5, 7, 10); lintelX(U, 5, 6, 7);
  wallZ(U, 5, 0, 3); wallZ(U, 1.5, 0, 3); wallZ(U, 5, 5, 8);
  // stairwell
  box(U.group, 1.2, 0.04, 2, 0.6, -0.02, 4, 0x08090b); box(U.group, 0.05, 0.95, 2, 1.25, 0.47, 4, TRIM); collider(U, 0, 3, 1.28, 5);
  windowPane(U, 0.07, 1.7, 4, 1.0, 0.9, 'z');
  W.stairsDown = hot(U.group, 1.2, 0.9, 4, 0.4, 1.8, 1.6);
  W.landingLamp = lamp(U, 4.6, 2.15, 4, 7, { dist: 11 });
  W.switchPlate = box(U.group, 0.085, 0.085, 0.02, 5.55, 1.2, 4.93, 0xf0eee8); box(U.group, 0.03, 0.045, 0.015, 5.55, 1.2, 4.915, 0xd8d5cc);
  W.switchHot = hot(U.group, 5.55, 1.2, 4.9, 0.45, 0.45, 0.2);
  // her room
  const nb = bed(U, 8, 0.25, 9.9, 1.25, '+x', 0x9aa3b4); nb.pillow(0.75, 0.6); W.laylaBedHot = hot(U.group, 8.9, 0.6, 0.75, 1.9, 0.7, 1.0);
  windowPane(U, 7.4, 1.6, 0.07, 1.2, 1.0, 'x');
  box(U.group, 1.4, 0.03, 0.28, 9.84, 1.4, 2.2, 0xe9e6df).rotation.y = Math.PI / 2;
  W.rabbit = new THREE.Group(); { const m = mat(0xb9a892); const b = new THREE.Mesh(new THREE.SphereGeometry(0.09, 10, 8), m); b.scale.y = 1.2; W.rabbit.add(b);
    const hd = new THREE.Mesh(new THREE.SphereGeometry(0.065, 10, 8), m); hd.position.y = 0.15; W.rabbit.add(hd);
    [-1, 1].forEach(s => { const e = new THREE.Mesh(new THREE.CapsuleGeometry(0.018, 0.12, 3, 6), m); e.position.set(s * 0.03, 0.27, 0); e.rotation.z = -s * 0.15; W.rabbit.add(e); }); }
  W.rabbit.visible = false; scene.add(W.rabbit);
  table(U, 7.75, 2.68, 0.9, 0.5, 0.66, 0xe9e6df); box(U.group, 0.22, 0.012, 0.3, 7.7, 0.69, 2.66, 0x4a6a8a);
  W.deskHot = hot(U.group, 7.75, 0.75, 2.68, 0.8, 0.4, 0.5);
  W.pillowHot = hot(U.group, 9.55, 0.6, 0.75, 0.5, 0.4, 0.7);
  W.scarf = box(U.group, 0.3, 0.03, 0.14, 9.3, 0.5, 0.95, 0x8a8d92); W.scarf.visible = false;
  W.shoebox = box(U.group, 0.32, 0.12, 0.2, 8.5, 0.07, 1.36, 0x6a5a4a); W.boxHot = hot(U.group, 8.5, 0.15, 1.4, 0.6, 0.4, 0.4);
  W.hairHot = hot(U.group, 7.7, 0.55, 1.75, 0.6, 1.0, 0.6);
  W.rabbitHot = hot(U.group, 9.7, 1.55, 2.2, 0.5, 0.6, 0.6);
  const ch = chair(U, 5.7, 0.7, 90, 0xe9e6df);
  W.clothes = new THREE.Group(); [0x8a3d3a, 0x44506a, 0xd8d2c4, 0x56705c].forEach((c, i) => box(W.clothes, 0.3, 0.035, 0.26, 0, 0.49 + i * 0.037, 0, c)); W.clothes.position.set(5.7, 0, 0.7); U.group.add(W.clothes);
  W.clothesHot = hot(U.group, 5.7, 0.6, 0.7, 0.6, 0.6, 0.6); collider(U, 5.45, 0.45, 5.95, 0.95);
  W.laylaLamp = lamp(U, 7.5, 2.1, 1.6, 4.5, { night: false });
  W.doorPivot = new THREE.Group(); W.doorPivot.position.set(6.02, 0, 3); U.group.add(W.doorPivot);
  W.door = box(W.doorPivot, 0.96, 2.05, 0.045, 0.48, 1.025, 0, 0xe4e0d6); box(W.doorPivot, 0.03, 0.03, 0.12, 0.86, 1.0, 0, 0x8c8f8a);
  W.doorCollider = collider(U, 6, 2.9, 7, 3.1); W.doorCollider.on = false;
  // bathroom
  slab(U, 1.5, 0, 5, 3, -0.02, 0xa9b0b2).scale.y = 0.07;
  box(U.group, 0.6, 0.14, 0.44, 3.1, 0.85, 0.3, 0xf2f2ef); box(U.group, 0.14, 0.78, 0.14, 3.1, 0.39, 0.3, 0xf2f2ef); collider(U, 2.8, 0, 3.4, 0.55);
  box(U.group, 0.5, 0.7, 0.03, 3.1, 1.6, 0.08, 0x9fb0b8);
  box(U.group, 1.5, 0.55, 0.75, 2.3, 0.275, 2.55, 0xf2f2ef); collider(U, 1.5, 2.15, 3.05, 3);
  const cup = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.03, 0.09, 10), mat(0xc7d3d6)); cup.position.set(3.3, 0.965, 0.22); U.group.add(cup);
  W.brushBig = [box(U.group, 0.012, 0.17, 0.012, 3.31, 1.02, 0.21, 0x3f5d7a), box(U.group, 0.012, 0.17, 0.012, 3.285, 1.02, 0.23, 0x4a7a5a)];
  W.brushBig[0].rotation.z = 0.2; W.brushBig[1].rotation.z = -0.25;
  W.brush = box(U.group, 0.011, 0.14, 0.011, 3.3, 1.0, 0.2, 0xd9a13a); W.brush.rotation.x = 0.25;
  W.brushHot = hot(U.group, 3.3, 1.02, 0.25, 0.4, 0.4, 0.4);
  W.bathLamp = lamp(U, 3.2, 2.2, 1.5, 4, { night: false });
  // master bedroom
  const mb = bed(U, 7.6, 5.85, 9.9, 7.65, '+x', 0x6f7684); mb.pillow(6.3, 0.7); mb.pillow(7.2, 0.7);
  W.peterLump = box(U.group, 1.6, 0.26, 0.5, 8.75, 0.55, 7.2, 0x6f7684);
  windowPane(U, 9.93, 1.6, 6.9, 1.2, 1.0, 'z');
  box(U.group, 0.4, 0.45, 0.4, 9.7, 0.225, 5.45, 0x4a3f36);
  box(U.group, 0.6, 1.9, 1.8, 5.4, 0.95, 6.8, 0x5a4c40); collider(U, 5, 5.9, 5.72, 7.7);
  W.masterLamp = lamp(U, 7.2, 2.15, 6.6, 5, { night: false });

  // ------------------------------------------------ market
  const M = makeArea('market', 200); W.market = M;
  box(M.group, 60, 0.1, 60, 20, -0.05, 20, 0x5b5a57);
  for (let i = 0; i < 9; i++) box(M.group, 60, 0.005, 0.06, 20, 0.004, 6 + i * 4, 0x4d4c4a);
  collider(M, 2, 2, 38, 3); collider(M, 2, 37, 38, 38); collider(M, 2, 2, 3, 38); collider(M, 37, 2, 38, 38);
  const bricks = [0x6e4a3c, 0x7b5a48, 0x584038, 0x86705c, 0x5f4a44, 0x70564a];
  for (let i = 0; i < 12; i++) { const w = 3.4, hh = 8 + (i * 37 % 5), c = bricks[i % 6];
    box(M.group, w - 0.1, hh, 3, 1 + i * w, hh / 2, 0.5, c); box(M.group, w - 0.1, hh, 3, 1 + i * w, hh / 2, 39.5, bricks[(i + 3) % 6]);
    box(M.group, 3, hh, w - 0.1, 0.5, hh / 2, 1 + i * w, bricks[(i + 1) % 6]); box(M.group, 3, hh, w - 0.1, 39.5, hh / 2, 1 + i * w, bricks[(i + 4) % 6]); }
  const stall = (x, z, awn, goods, facing = 1) => {
    box(M.group, 3, 0.9, 1.1, x, 0.45, z, 0x77705f); box(M.group, 3.4, 0.08, 2.2, x, 2.35, z + facing * 0.3, awn);
    [[-1.6, -0.7], [1.6, -0.7], [-1.6, 1.3], [1.6, 1.3]].forEach(([dx, dz]) => box(M.group, 0.05, 2.35, 0.05, x + dx, 1.17, z + facing * dz, 0x8c8f8a));
    goods && goods.forEach((c, i) => box(M.group, 0.8, 0.16, 0.7, x - 1 + i * 1, 0.98, z, c));
    collider(M, x - 1.6, z - 0.65, x + 1.6, z + 0.65);
  };
  stall(20, 14, 0x9a5a3a, null);
  // fruit: crates with oranges, apples, pears
  const orangeGeo = new THREE.SphereGeometry(0.055, 8, 6);
  const fruit = (cx, color) => { box(M.group, 0.85, 0.14, 0.75, cx, 0.97, 14, 0x9a8055); const im = new THREE.InstancedMesh(orangeGeo, mat(color), 42), d = new THREE.Object3D();
    for (let i = 0; i < 42; i++) { d.position.set(cx - 0.34 + (i % 7) * 0.113, 1.07 + (i > 27 ? 0.07 : 0), 13.72 + Math.floor((i % 28) / 7) * 0.118 + (i > 27 ? 0.06 : 0)); d.updateMatrix(); im.setMatrixAt(i, d.matrix); } M.group.add(im); };
  fruit(20, 0xe07a1e); fruit(19.05, 0x8c9a3a); fruit(20.95, 0xa83a2c);
  W.orangesHot = hot(M.group, 20, 1.1, 14, 1.0, 0.6, 0.9);
  place(W.vendor = figure({ coat: 0x4e5a48, hair: 0x777068 }), M, 20.3, 13.1, 0);
  const bench = (x, z) => { box(M.group, 1.5, 0.06, 0.42, x, 0.45, z, 0x5b4a3a); box(M.group, 1.5, 0.3, 0.05, x, 0.75, z - 0.2, 0x5b4a3a);
    box(M.group, 0.06, 0.45, 0.4, x - 0.65, 0.225, z, 0x3a3a3c); box(M.group, 0.06, 0.45, 0.4, x + 0.65, 0.225, z, 0x3a3a3c); collider(M, x - 0.75, z - 0.25, x + 0.75, z + 0.25); };
  bench(22.6, 16.4); W.benchFruit = { x: 22.6, z: 16.4 };
  stall(9, 21, 0x4e6a7e, [0xd9e2e6, 0xc4d0d6, 0xd9e2e6]);
  for (let i = 0; i < 10; i++) box(M.group, 0.3, 0.05, 0.1, 8.1 + (i % 5) * 0.42, 1.09, 20.85 + Math.floor(i / 5) * 0.3, 0x8b96a0).rotation.y = 0.4;
  place(figure({ coat: 0xd8d8d2, hair: 0x2a2624 }), M, 9.4, 20.0, 0);
  bench(9, 23.6); W.benchFish = { x: 9, z: 23.6 }; W.benchFishHot = hot(M.group, 9, 0.6, 23.6, 1.5, 0.8, 0.6);
  [[14, 9, 0x6a7a52, [0x9a8a5a, 0x7a8a4a, 0xb0a070]], [27, 9, 0x8a4a4a, [0xc8b890, 0xa89870]], [28, 21, 0x6a5a7a, [0x7a6a8a, 0x5a6a8a, 0x8a7a6a]], [15, 29, 0x7a6a4a, [0xd8c8a0, 0xb8a880]], [24, 30, 0x4a6a5a, [0x8aa07a]]]
    .forEach(([x, z, a, g]) => stall(x, z, a, g));
  const coats = [0x4a5058, 0x5a4a44, 0x3e4a44, 0x6a6258, 0x44485a, 0x5a5560];
  [[17, 15.5, 40], [24.5, 13.5, -120], [13.5, 11, 10], [26, 11.2, -30], [29.5, 22.5, 180], [16, 27, 150], [22.5, 28, 170], [12.5, 18, 80], [31, 16, -90], [19, 22, 20], [25, 24, -160], [7.2, 26.5, 100], [33, 26, 60], [11.5, 31, 0]]
    .forEach(([x, z, r], i) => place(figure({ coat: coats[i % 6], hair: [0x2a2624, 0x8a8478, 0x5a4030][i % 3], h: 1.62 + (i % 4) * 0.05 }), M, x, z, r));
  // the car
  const car = new THREE.Group(); car.position.set(33, 0, 31); M.group.add(car);
  box(car, 1.7, 0.6, 4.0, 0, 0.6, 0, 0x4e5c66); box(car, 1.55, 0.55, 2.0, 0, 1.15, -0.2, 0x39444c);
  [[-0.85, -1.3], [0.85, -1.3], [-0.85, 1.3], [0.85, 1.3]].forEach(([x, z]) => { const w = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.3, 0.2, 14), mat(0x16171a)); w.rotation.z = Math.PI / 2; w.position.set(x, 0.3, z); car.add(w); });
  collider(M, 32.1, 29, 33.9, 33); W.carHot = hot(M.group, 32.1, 0.9, 30.8, 0.5, 1.4, 1.6);
  W.marketSun = new THREE.DirectionalLight(0xdfe4ea, 0.9); W.marketSun.position.set(10, 30, 5); W.marketSun.target.position.set(20, 0, 20); M.group.add(W.marketSun, W.marketSun.target);

  // ------------------------------------------------ car interior
  const C = makeArea('car', 300); W.car = C;
  box(C.group, 9, 0.05, 240, 0, -0.02, -100, 0x3c3d40);
  box(C.group, 80, 0.04, 240, 0, -0.06, -100, 0x4a4f3c);
  W.dashes = []; for (let i = 0; i < 24; i++) W.dashes.push(box(C.group, 0.14, 0.01, 2.4, -1.6, 0.01, -i * 9, 0xd8d6cc));
  W.posts = []; for (let i = 0; i < 16; i++) { const g = new THREE.Group(); const side = i % 2 ? 1 : -1;
    if (i % 4 < 2) { box(g, 0.3, 4.5, 0.3, 0, 2.25, 0, 0x3a2f28); const c = new THREE.Mesh(new THREE.SphereGeometry(2, 7, 6), mat([0x8a5a2a, 0x9a6a2a, 0x7a4a2a, 0x6a5a3a][i % 4])); c.position.y = 5.2; c.scale.y = 0.8; g.add(c); }
    else { box(g, 0.1, 6, 0.1, 0, 3, 0, 0x6a6e72); box(g, 1.2 * -side, 0.08, 0.1, -side * 0.6, 6, 0, 0x6a6e72); }
    g.position.set(side * (i % 4 < 2 ? 8 : 5.4) - 1.6, 0, -i * 13); C.group.add(g); W.posts.push(g); }
  W.roundabout = new THREE.Group(); { const isl = new THREE.Mesh(new THREE.CylinderGeometry(7, 7, 0.5, 28), mat(0x5a6a3c)); isl.position.y = 0.25; W.roundabout.add(isl);
    box(W.roundabout, 1.6, 1.0, 0.06, 0, 1.9, 7.1, 0x2a4a8a); box(W.roundabout, 0.08, 1.9, 0.08, 0, 0.95, 7.1, 0x8c8f8a);
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.28, 0.06, 6, 16), new THREE.MeshBasicMaterial({ color: 0xf0f0ee })); ring.position.set(0, 1.9, 7.14); W.roundabout.add(ring); }
  W.roundabout.position.set(-1.6, 0, -400); C.group.add(W.roundabout);
  // cabin
  box(C.group, 1.6, 0.42, 0.5, 0, 0.74, -0.75, 0x33373d); box(C.group, 1.6, 0.06, 1.3, 0, 0.84, -1.6, 0x4e5c66);
  box(C.group, 0.07, 1.0, 0.07, -0.8, 1.45, -0.72, 0x1c1e22).rotation.x = -0.5; box(C.group, 0.07, 1.0, 0.07, 0.8, 1.45, -0.72, 0x1c1e22).rotation.x = -0.5;
  box(C.group, 1.7, 0.08, 1.2, 0, 1.78, -0.1, 0x2a2d32);
  box(C.group, 0.08, 1.0, 2, -0.82, 0.6, 0.2, 0x1c1e22); box(C.group, 0.08, 1.0, 2, 0.82, 0.6, 0.2, 0x1c1e22);
  W.wheel = new THREE.Mesh(new THREE.TorusGeometry(0.19, 0.022, 8, 24), mat(0x0e0f11)); W.wheel.position.set(-0.36, 0.93, -0.5); W.wheel.rotation.x = -0.35; C.group.add(W.wheel);
  box(C.group, 0.12, 0.1, 0.03, 0.02, 1.52, -0.55, 0x0e0f11); // mirror
  W.childSeat = box(C.group, 0.4, 0.5, 0.4, 0.4, 0.6, 0.75, 0x7a3a3a); // empty child seat behind
  W.keyHot = hot(C.group, -0.1, 0.85, -0.52, 0.3, 0.3, 0.2); box(C.group, 0.03, 0.05, 0.02, -0.1, 0.85, -0.49, 0xc8c8c0);
  W.carSun = new THREE.DirectionalLight(0xdfe4ea, 1.0); W.carSun.position.set(-6, 20, 12); W.carSun.target.position.set(0, 0, -10); C.group.add(W.carSun, W.carSun.target);

  // ------------------------------------------------ office
  const O = makeArea('office', 400); W.office = O;
  slab(O, 0, 0, 5, 4.4, -0.03, 0x66707a); slab(O, 0, 0, 5, 4.4, H + 0.03, CEIL);
  wallX(O, 0, 0, 5, 0xd6d3cb); wallX(O, 4.4, 0, 5, 0xd6d3cb); wallZ(O, 0, 0, 4.4, 0xd6d3cb); wallZ(O, 5, 0, 4.4, 0xd6d3cb);
  windowPane(O, 0.07, 1.55, 1.6, 1.6, 1.2, 'z');
  for (let i = 0; i < 9; i++) box(O.group, 0.02, 0.03, 1.6, 0.12, 1.02 + i * 0.13, 1.6, 0xe8e6e0);
  chair(O, 2.5, 1.15, 0, 0x4a5560); chair(O, 2.5, 3.1, 180, 0x4a5560);
  table(O, 3.45, 2.1, 0.5, 0.5, 0.5, 0x8a7a66, false); box(O.group, 0.22, 0.1, 0.12, 3.45, 0.58, 2.1, 0xe9eef0); box(O.group, 0.05, 0.06, 0.04, 3.45, 0.65, 2.1, 0xffffff);
  box(O.group, 0.3, 0.3, 0.3, 4.5, 0.15, 0.5, 0x6a5a4a); { const p = new THREE.Mesh(new THREE.SphereGeometry(0.4, 8, 6), mat(0x4a6a4a)); p.position.set(4.5, 0.8, 0.5); p.scale.y = 1.4; O.group.add(p); }
  box(O.group, 0.9, 0.6, 0.03, 2.5, 1.6, 0.08, 0x8a9aa4);
  { const cl = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.16, 0.03, 20), mat(0xf0eee8)); cl.rotation.x = Math.PI / 2; cl.position.set(4.0, 1.9, 0.08); O.group.add(cl); }
  W.officeLamp = lamp(O, 2.5, 2.2, 2.2, 5);

  // ------------------------------------------------ cast
  W.girl = figure({ h: 1.24, coat: 0x8a8f9c, legs: 0x4a4f5c, hair: 0x4a3626, long: true, eyes: true });
  W.small = figure({ h: 1.06, coat: 0xd9b23a, legs: 0x3a4a6a, hair: 0x4a3626, long: true, eyes: true }); // Layla at five, red coat
  W.peter = figure({ h: 1.82, coat: 0x4a5a52, legs: 0x2c3038, hair: 0x4a4038 });
  W.mother = figure({ h: 1.6, coat: 0x7a5a6a, legs: 0x3a3438, hair: 0xb8b2aa });
  W.psych = figure({ h: 1.7, coat: 0x3e4a5a, legs: 0x2a2c32, hair: 0x6a4a3a, long: true });
  [W.girl, W.small, W.peter, W.mother, W.psych].forEach(f => { f.visible = false; scene.add(f); });
  return W;
}
