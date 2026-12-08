// Core: renderer, first-person controller, collision, interaction, areas.
import * as THREE from 'three';

export const canvas = document.getElementById('view');
export const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.75));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;

export const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0a0c10);
scene.fog = new THREE.Fog(0x0a0c10, 6, 26);
export const camera = new THREE.PerspectiveCamera(68, 1, 0.05, 120);
camera.rotation.order = 'YXZ';
scene.add(camera);

export const player = {
  x: 0, z: 0, yaw: 0, pitch: 0, height: 1.62, speed: 2.1, radius: 0.27,
  canMove: true, canLook: true, sens: 1, limit: null, // limit: {yaw, pitch, dy, dp}
  bob: 0, force: null, // force: {yaw, pitch, k}
};
export const areas = {};       // name -> {group, colliders:[], ox}
export let activeArea = null;
const interactables = new Set();
const SPEED = +(new URLSearchParams(location.search).get('speed') || 1); // test aid: fast-forward
export const keys = {};
export const state = { speed: 1, paused: false, auto: false, locked: false, time: 0, onFrame: new Set(), promptEl: null, current: null, started: false };

function resize() {
  const w = window.innerWidth, h = window.innerHeight;
  renderer.setSize(w, h, false);
  camera.aspect = w / h; camera.updateProjectionMatrix();
}
window.addEventListener('resize', resize); resize();

// ---------- input ----------
window.addEventListener('keydown', e => {
  if (e.code === 'Tab') e.preventDefault();
  if (!keys[e.code]) { keys[e.code] = true; listeners.forEach(f => f(e.code)); }
});
window.addEventListener('keyup', e => { keys[e.code] = false; });
window.addEventListener('blur', () => { for (const k in keys) keys[k] = false; });
const listeners = new Set();
export function onKey(f) { listeners.add(f); return () => listeners.delete(f); }

let dragging = false;
canvas.addEventListener('mousedown', () => { dragging = true; if (state.started && !state.noLock) lock(); });
window.addEventListener('mouseup', () => { dragging = false; });
window.addEventListener('mousemove', e => {
  if (!player.canLook || state.paused) return;
  if (!state.locked && !dragging) return;
  const s = 0.0022 * player.sens;
  player.yaw -= e.movementX * s;
  player.pitch -= e.movementY * s;
  clampLook();
});
export function lock() { try { const p = canvas.requestPointerLock(); if (p && p.catch) p.catch(() => {}); } catch (e) {} }
export function unlock() { if (document.pointerLockElement) document.exitPointerLock(); }
document.addEventListener('pointerlockchange', () => {
  state.locked = document.pointerLockElement === canvas;
  if (!state.locked && state.started && !state.noLock && !state.auto) setPaused(true);
  if (state.locked) setPaused(false);
});
export function setPaused(p) {
  state.paused = p;
  document.getElementById('pause').classList.toggle('on', p);
  state.onPause && state.onPause(p);
}
document.getElementById('pause').addEventListener('click', () => { setPaused(false); lock(); });

function clampLook() {
  const L = player.limit;
  if (L) {
    let d = angDiff(player.yaw, L.yaw);
    d = Math.max(-L.dy, Math.min(L.dy, d));
    player.yaw = L.yaw + d;
    player.pitch = Math.max(L.pitch - L.dp, Math.min(L.pitch + L.dp, player.pitch));
  }
  player.pitch = Math.max(-1.35, Math.min(1.35, player.pitch));
}
export function angDiff(a, b) { let d = (a - b) % (Math.PI * 2); if (d > Math.PI) d -= Math.PI * 2; if (d < -Math.PI) d += Math.PI * 2; return d; }
export function yawTo(tx, tz) { return Math.atan2(-(tx - player.x), -(tz - player.z)); }

// ---------- areas ----------
export function makeArea(name, ox) {
  const group = new THREE.Group(); group.position.x = ox; group.visible = false; scene.add(group);
  return (areas[name] = { name, group, colliders: [], ox });
}
export function setArea(name) {
  for (const k in areas) areas[k].group.visible = k === name;
  activeArea = areas[name];
}
export function teleport(area, x, z, yawDeg, pitchDeg = 0) {
  if (area) setArea(area);
  player.x = x + activeArea.ox; player.z = z; player.limit = null; player.force = null;
  if (yawDeg !== undefined) { player.yaw = yawDeg * Math.PI / 180; player.pitch = pitchDeg * Math.PI / 180; }
}
export function collider(area, x1, z1, x2, z2) {
  const c = { minX: Math.min(x1, x2) + area.ox, maxX: Math.max(x1, x2) + area.ox, minZ: Math.min(z1, z2), maxZ: Math.max(z1, z2), on: true };
  area.colliders.push(c); return c;
}
function blocked(x, z) {
  const r = player.radius;
  for (const c of activeArea.colliders) {
    if (c.on && x > c.minX - r && x < c.maxX + r && z > c.minZ - r && z < c.maxZ + r) return true;
  }
  return false;
}

// ---------- interaction ----------
const ray = new THREE.Raycaster();
export function interactable(obj, prompt, onUse, dist = 2.3) {
  const it = { obj, prompt, onUse, dist, on: true };
  interactables.add(it);
  it.remove = () => interactables.delete(it);
  return it;
}
export function clearInteractables() { interactables.clear(); }
function findTarget() {
  if (!player.canLook && !state.allowUseWhileLocked) return null;
  ray.setFromCamera({ x: 0, y: 0 }, camera);
  let best = null, bd = 1e9;
  for (const it of interactables) {
    if (!it.on) continue;
    let o = it.obj, vis = true;
    while (o) { if (!o.visible && !o.userData.hot) { vis = false; break; } o = o.parent; }
    if (!vis) continue;
    const hit = ray.intersectObject(it.obj, true)[0];
    if (hit && hit.distance < it.dist && hit.distance < bd) { best = it; bd = hit.distance; }
  }
  return best;
}
onKey(code => {
  if ((code === 'KeyE' || code === 'Enter') && !state.paused) {
    if (state.forced) { const f = state.forced; setForced(null); f.onUse(); }
    else if (state.current) { const it = state.current; state.current = null; it.onUse(it); }
  }
});
canvas.addEventListener('click', () => {
  if (state.noLock && state.current && !state.paused) { const it = state.current; state.current = null; it.onUse(it); }
});

function showPrompt(text) {
  const el = document.getElementById('prompt');
  if (text) { el.innerHTML = '<b>E</b>' + text; el.classList.add('on'); } else el.classList.remove('on');
}
export function setForced(f) { state.forced = f; state.current = null; showPrompt(f && f.prompt); }

// ---------- loop ----------
const clock = new THREE.Clock();
function frame() {
  requestAnimationFrame(frame);
  const dt = Math.min(clock.getDelta(), 0.05);
  if (state.paused) { renderer.render(scene, camera); return; }
  state.time += dt;
  // movement
  let moving = false;
  if (player.canMove && activeArea) {
    let f = (keys.KeyW || keys.ArrowUp ? 1 : 0) - (keys.KeyS || keys.ArrowDown ? 1 : 0);
    let s = (keys.KeyD || keys.ArrowRight ? 1 : 0) - (keys.KeyA || keys.ArrowLeft ? 1 : 0);
    if (f || s) {
      const l = Math.hypot(f, s); f /= l; s /= l;
      const sin = Math.sin(player.yaw), cos = Math.cos(player.yaw);
      const dx = (-sin * f + cos * s) * player.speed * dt;
      const dz = (-cos * f - sin * s) * player.speed * dt;
      if (!blocked(player.x + dx, player.z)) player.x += dx;
      if (!blocked(player.x, player.z + dz)) player.z += dz;
      moving = true;
    }
  }
  if (player.force) {
    const F = player.force, k = 1 - Math.exp(-dt * (F.k || 4));
    player.yaw += angDiff(F.yaw, player.yaw) * k;
    player.pitch += (F.pitch - player.pitch) * k;
  }
  player.bob += moving ? dt * player.speed * 3.4 : 0;
  const bobY = moving ? Math.sin(player.bob * 2) * 0.018 : 0;
  camera.position.set(player.x, player.height + bobY, player.z);
  camera.rotation.set(player.pitch, player.yaw, 0);
  for (const f of state.onFrame) f(dt * SPEED, state.time);
  const t = state.forced ? null : findTarget();
  if (t !== state.current) {
    state.current = t;
    if (!state.forced) showPrompt(t && t.prompt);
  }
  renderer.render(scene, camera);
}
export function start() { state.speed = SPEED; state.interactables = interactables; requestAnimationFrame(frame); }
export function everyFrame(f) { state.onFrame.add(f); return () => state.onFrame.delete(f); }
export { THREE };
