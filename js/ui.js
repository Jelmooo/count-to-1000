// Screen-space things: fades, cards, choices, the notebook, and the colour of the house.
import { THREE, scene, state, canvas, onKey, lock, unlock, renderer } from './engine.js';
import { lamps, windows } from './world.js';

const $ = id => document.getElementById(id);
const sleep = ms => new Promise(r => setTimeout(r, state.auto ? 3 : ms));

export async function fade(toBlack, ms = 1200) {
  const el = $('fade'); el.style.transition = `opacity ${state.auto ? 0 : ms}ms`; el.style.opacity = toBlack ? 1 : 0;
  await sleep(ms);
}
export function cut(black) { const el = $('fade'); el.style.transition = 'none'; el.style.opacity = black ? 1 : 0; }
export async function card(title, sub = '', ms = 2800) {
  $('card-title').textContent = title; $('card-sub').textContent = sub;
  $('card').classList.add('on'); await sleep(ms); $('card').classList.remove('on'); await sleep(1200);
}
export function objective(text) { $('objective').textContent = text || ''; }
export function clockText(t) { const el = $('clock'); el.style.display = t ? 'block' : 'none'; el.textContent = t || ''; }

// ---------- notebook ----------
export const proofs = [];
export function resetProofs() { proofs.length = 0; render(); }
export function proof(text, truth, quiet = false) {
  proofs.push({ text, truth, struck: false }); render();
  if (!quiet) toast('Proof', text);
}
export function strike(i) { if (proofs[i]) { proofs[i].struck = true; render(); toast('', `<s>${proofs[i].text}</s><br>${proofs[i].truth}`, 4200); } }
function render() {
  $('notebook-list').innerHTML = proofs.map(p => `<li class="${p.struck ? 'struck' : ''}">${p.text}${p.struck ? `<em>${p.truth}</em>` : ''}</li>`).join('') || '<li style="list-style:none;opacity:.5">Nothing yet.</li>';
}
let toastTimer = null;
export function toast(label, html, ms = 4500) {
  const el = $('toast'); el.innerHTML = (label ? `<small>${label} &middot; Tab</small>` : '') + html; el.classList.add('on');
  clearTimeout(toastTimer); toastTimer = setTimeout(() => el.classList.remove('on'), ms);
}
onKey(code => { if (code === 'Tab' && state.started) $('notebook').classList.toggle('on'); });
export function paper(html) { $('paper-body').innerHTML = html || ''; $('paper').classList.toggle('on', !!html); }
export function letter(on) { $('letter').classList.toggle('on', on); }

// ---------- choices ----------
export function choice(options, autoPick = options.length - 1) {
  return new Promise(resolve => {
    if (state.auto) return setTimeout(() => resolve(autoPick), 3);
    const el = $('choices'); el.innerHTML = '';
    const done = i => { off(); el.classList.remove('on'); state.noLock = false; lock(); resolve(i); };
    options.forEach((o, i) => { const b = document.createElement('button'); b.innerHTML = `<i>${i + 1}</i>${o}`; b.onclick = () => done(i); el.appendChild(b); });
    const off = onKey(code => { const m = /^(Digit|Numpad)(\d)$/.exec(code); if (m && +m[2] >= 1 && +m[2] <= options.length) done(+m[2] - 1); });
    state.noLock = true; unlock(); el.classList.add('on');
  });
}

// ---------- mood ----------
const cWarm = new THREE.Color(0xffcf9a), cCold = new THREE.Color(0xc4d6ff), cGold = new THREE.Color(0xffb46a);
const wDay = new THREE.Color(0xc2beb2), wColdDay = new THREE.Color(0xa3b8d0), wNight = new THREE.Color(0x0c121c), tmp = new THREE.Color();
export const moodState = {};
export function mood(m) {
  Object.assign(moodState, { night: false, dusk: false, cold: 0, warm: false, outdoor: false, on: [], vignette: null, filter: '', grade: null }, m);
  const s = moodState, W = state.world;
  const bg = s.outdoor ? (s.outdoor === true ? 0x9b9fa2 : s.outdoor) : (s.night ? 0x040509 : 0x0c0d10);
  scene.background.set(bg); scene.fog.color.set(bg); scene.fog.near = s.outdoor ? 8 : 5; scene.fog.far = s.outdoor ? 60 : 24;
  W.hemi.intensity = s.outdoor ? 1.9 : s.night ? 0.28 : s.dusk ? 0.32 : 0.75;
  W.hemi.groundColor.set(s.outdoor ? 0x8a8780 : 0x4a4238);
  W.hemi.color.copy(tmp.set(0xcfc9bd).lerp(new THREE.Color(0xa8bcd8), s.night ? 1 : s.cold));
  for (const L of lamps) {
    const on = s.on.includes(L);
    L.light.intensity = on ? L.base * (s.warm ? 1.15 : 1 - s.cold * 0.25) : 0;
    L.light.color.copy(s.warm ? cGold : tmp.copy(cWarm).lerp(cCold, s.cold));
    if (L.bulb) L.bulb.material.color.copy(on ? L.light.color : tmp.set(0x2a2a2c));
  }
  for (const w of windows) {
    if (s.night) { w.m.color.copy(wNight); w.light.color.set(0x5a74a8); w.light.intensity = 3.2; }
    else { w.m.color.copy(tmp.copy(wDay).lerp(wColdDay, s.cold)); if (s.dusk) w.m.color.multiplyScalar(0.3);
      w.light.color.copy(w.m.color); w.light.intensity = s.dusk ? 1.2 : 5; }
  }
  const g = $('grade');
  if (s.grade) { g.style.background = s.grade[0]; g.style.opacity = s.grade[1]; }
  else if (s.warm) { g.style.background = '#e09a4a'; g.style.opacity = 0.55; }
  else { g.style.background = '#5f7fa8'; g.style.opacity = s.cold * 0.75; }
  $('vignette').style.opacity = s.vignette ?? (s.outdoor ? 0.45 : 0.6 + s.cold * 0.35);
  canvas.style.filter = s.filter || (s.warm || s.outdoor ? '' : `saturate(${1 - s.cold * 0.45})`);
  canvas.style.transition = 'filter 3s';
  renderer.toneMappingExposure = s.exposure || (s.night ? 1.1 : 1 + s.cold * 0.3);
}
