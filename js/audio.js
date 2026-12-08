// Voice (pre-rendered files with a speech-synthesis fallback) and procedural sound.
import { state } from './engine.js';

let ctx = null, master = null, script = null;
export const opts = { subtitles: true };
const subEl = document.getElementById('subtitle');

export async function loadScript() {
  script = await (await fetch('data/script.json')).json();
  return script;
}
export function initAudio() {
  if (ctx) return;
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC) return;
  ctx = new AC(); master = ctx.createGain(); master.gain.value = 0.9; master.connect(ctx.destination);
  if (ctx.state === 'suspended') ctx.resume();
}
state.onPause = p => { if (ctx) (p ? ctx.suspend() : ctx.resume()); if (currentVoice) (p ? currentVoice.pause() : currentVoice.play().catch(() => {})); };

// ---------- voice ----------
let currentVoice = null;
const FALLBACK = { // Web Speech settings when no audio file is present
  lisa_vo: { pitch: 1.0, rate: 0.9 }, lisa: { pitch: 1.0, rate: 0.95 }, peter: { pitch: 0.7, rate: 0.95 },
  layla: { pitch: 1.7, rate: 0.85 }, layla_true: { pitch: 1.7, rate: 0.8 }, psych: { pitch: 0.9, rate: 0.88 }, mother: { pitch: 0.8, rate: 0.95 }, officer: { pitch: 0.6, rate: 1 },
};
function showSub(who, text) {
  if (!opts.subtitles) return;
  const sp = script.speakers[who];
  subEl.className = 'on' + (sp.inner ? ' inner' : '');
  subEl.innerHTML = `<span class="who">${sp.name}</span><span class="txt">${text}</span>`;
}
function hideSub() { subEl.classList.remove('on'); }
const sleep = ms => new Promise(r => setTimeout(r, ms));

export async function say(id, { gap = 350, volume = 1 } = {}) {
  const line = script.lines[id];
  if (!line) { console.warn('missing line', id); return; }
  const [who, text] = line;
  if (state.auto) { showSub(who, text); await sleep(15); hideSub(); return; }
  showSub(who, text);
  const ok = await playFile(`audio/vo/${id}.mp3`, volume);
  if (!ok) await speak(who, text);
  hideSub();
  await sleep(gap / state.speed);
}
function playFile(url, volume) {
  return new Promise(resolve => {
    const a = new Audio(url); a.volume = volume; a.playbackRate = state.speed; currentVoice = a;
    let done = false; const fin = v => { if (!done) { done = true; currentVoice = null; resolve(v); } };
    a.addEventListener('ended', () => fin(true));
    a.addEventListener('error', () => fin(false));
    a.play().catch(() => fin(false));
  });
}
function speak(who, text) {
  return new Promise(resolve => {
    const est = 900 + text.length * 62;
    const synth = window.speechSynthesis;
    if (!synth || !window.SpeechSynthesisUtterance) return setTimeout(resolve, est);
    const u = new SpeechSynthesisUtterance(text), f = FALLBACK[who] || {};
    const vs = synth.getVoices().filter(v => /^en/i.test(v.lang));
    const male = who === 'peter' || who === 'officer';
    u.voice = vs.find(v => male ? /male|daniel|george|david|james/i.test(v.name) && !/female/i.test(v.name) : /female|samantha|kate|serena|zira|susan|karen/i.test(v.name)) || vs[0] || null;
    u.pitch = f.pitch || 1; u.rate = f.rate || 1;
    let done = false; const fin = () => { if (!done) { done = true; resolve(); } };
    u.onend = fin; u.onerror = fin; setTimeout(fin, est * 2.5);
    synth.speak(u);
  });
}

// ---------- procedural sound ----------
function noiseBuffer(seconds = 2, brown = false) {
  const b = ctx.createBuffer(1, ctx.sampleRate * seconds, ctx.sampleRate), d = b.getChannelData(0);
  let last = 0;
  for (let i = 0; i < d.length; i++) {
    const w = Math.random() * 2 - 1;
    if (brown) { last = (last + 0.02 * w) / 1.02; d[i] = last * 3.5; } else d[i] = w;
  }
  return b;
}
function env(g, t, a, peak, r) { g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(peak, t + a); g.gain.exponentialRampToValueAtTime(0.0001, t + a + r); }

const loops = {};
// A looping bed: 'room' | 'market' | 'engine' | 'tap' | 'fire' | 'night'
export function bed(name, vol = 0.2, fadeS = 1.5) {
  if (!ctx) return;
  if (loops[name]) { loops[name].g.gain.linearRampToValueAtTime(vol, ctx.currentTime + fadeS); return; }
  const g = ctx.createGain(); g.gain.value = 0; g.connect(master);
  const src = ctx.createBufferSource(); src.loop = true;
  const f = ctx.createBiquadFilter();
  const nodes = [src];
  if (name === 'room' || name === 'night') { src.buffer = noiseBuffer(4, true); f.type = 'lowpass'; f.frequency.value = name === 'night' ? 180 : 320; }
  else if (name === 'market') { src.buffer = noiseBuffer(4, true); f.type = 'bandpass'; f.frequency.value = 520; f.Q.value = 0.5; }
  else if (name === 'tap') { src.buffer = noiseBuffer(2); f.type = 'highpass'; f.frequency.value = 2600; }
  else if (name === 'fire') { src.buffer = noiseBuffer(2); f.type = 'bandpass'; f.frequency.value = 1400; f.Q.value = 0.8;
    const lfo = ctx.createOscillator(), lg = ctx.createGain(); lfo.frequency.value = 11; lg.gain.value = 0.6; lfo.connect(lg); lg.connect(g.gain); lfo.start(); nodes.push(lfo); }
  else if (name === 'engine') { src.buffer = noiseBuffer(3, true); f.type = 'lowpass'; f.frequency.value = 240;
    const o = ctx.createOscillator(), og = ctx.createGain(); o.type = 'sawtooth'; o.frequency.value = 58; og.gain.value = 0.16;
    const of = ctx.createBiquadFilter(); of.type = 'lowpass'; of.frequency.value = 170; o.connect(of); of.connect(og); og.connect(g); o.start(); nodes.push(o); loops[name + '_osc'] = o; }
  src.connect(f); f.connect(g); src.start();
  g.gain.linearRampToValueAtTime(vol, ctx.currentTime + fadeS);
  loops[name] = { g, nodes };
}
export function bedOff(name, fadeS = 1.5) {
  const l = loops[name]; if (!l || !ctx) return;
  delete loops[name];
  l.g.gain.cancelScheduledValues(ctx.currentTime); l.g.gain.setValueAtTime(l.g.gain.value, ctx.currentTime);
  l.g.gain.linearRampToValueAtTime(0, ctx.currentTime + fadeS);
  setTimeout(() => { l.nodes.forEach(n => { try { n.stop(); } catch (e) {} }); l.g.disconnect(); }, fadeS * 1000 + 200);
}
export function allBedsOff(fadeS = 1) { Object.keys(loops).forEach(k => loops[k].g && bedOff(k, fadeS)); }
export function enginePitch(v) { const o = loops.engine_osc; if (o && ctx) o.frequency.setTargetAtTime(48 + v * 44, ctx.currentTime, 0.3); }

// The clock that isn't quite a clock: twenty-nine ticks, a held breath, and again.
let tickTimer = null, tickN = 0, tickVol = 0;
export function ticking(vol) {
  tickVol = vol;
  if (!ctx || tickTimer || vol <= 0) { if (vol <= 0 && tickTimer) { clearTimeout(tickTimer); tickTimer = null; } return; }
  const step = () => {
    if (!state.paused && tickVol > 0) {
      tickN++;
      if (tickN <= 29) tick(tickN % 2 ? 1900 : 1500, tickVol);
      else if (tickN >= 31) tickN = 0;
    }
    tickTimer = setTimeout(step, 1000);
  };
  step();
}
function tick(freq, vol) {
  const t = ctx.currentTime, o = ctx.createOscillator(), g = ctx.createGain();
  o.type = 'square'; o.frequency.value = freq; env(g, t, 0.001, vol, 0.035);
  const f = ctx.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = freq; f.Q.value = 6;
  o.connect(f); f.connect(g); g.connect(master); o.start(t); o.stop(t + 0.06);
}

let heartTimer = null; const heart = { bpm: 0, vol: 0 };
export function heartbeat(bpm, vol = 0.5) {
  heart.bpm = bpm; heart.vol = vol;
  if (!ctx || heartTimer || bpm <= 0) return;
  const step = () => {
    if (heart.bpm <= 0) { heartTimer = null; return; }
    if (!state.paused) { thump(0, heart.vol); thump(0.16, heart.vol * 0.7); }
    heartTimer = setTimeout(step, 60000 / heart.bpm);
  };
  step();
}
function thump(delay, vol) {
  const t = ctx.currentTime + delay, o = ctx.createOscillator(), g = ctx.createGain();
  o.frequency.setValueAtTime(70, t); o.frequency.exponentialRampToValueAtTime(38, t + 0.12);
  env(g, t, 0.008, vol, 0.16); o.connect(g); g.connect(master); o.start(t); o.stop(t + 0.25);
}

export function sfx(name) {
  if (!ctx || state.auto) return;
  const t = ctx.currentTime;
  if (name === 'thread') { // a taut thread, creaking
    for (let i = 0; i < 5; i++) {
      const o = ctx.createOscillator(), g = ctx.createGain(), tt = t + i * 0.11 + Math.random() * 0.04;
      o.type = 'triangle'; o.frequency.setValueAtTime(2300 + i * 260, tt); o.frequency.linearRampToValueAtTime(2500 + i * 300, tt + 0.07);
      env(g, tt, 0.004, 0.035, 0.08); o.connect(g); g.connect(master); o.start(tt); o.stop(tt + 0.12);
    }
  } else if (name === 'snap') {
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.type = 'triangle'; o.frequency.setValueAtTime(3400, t); o.frequency.exponentialRampToValueAtTime(900, t + 0.05);
    env(g, t, 0.001, 0.07, 0.09); o.connect(g); g.connect(master); o.start(t); o.stop(t + 0.15);
  } else if (name === 'click' || name === 'switch' || name === 'lighter') {
    const s = ctx.createBufferSource(), g = ctx.createGain(), f = ctx.createBiquadFilter();
    s.buffer = noiseBuffer(0.1); f.type = 'bandpass'; f.frequency.value = name === 'switch' ? 1800 : 3200; f.Q.value = 2;
    env(g, t, 0.001, name === 'switch' ? 0.4 : 0.25, 0.04); s.connect(f); f.connect(g); g.connect(master); s.start(t);
  } else if (name === 'door' || name === 'thud') {
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.frequency.setValueAtTime(110, t); o.frequency.exponentialRampToValueAtTime(50, t + 0.18);
    env(g, t, 0.005, 0.35, 0.25); o.connect(g); g.connect(master); o.start(t); o.stop(t + 0.4);
  } else if (name === 'paper') {
    const s = ctx.createBufferSource(), g = ctx.createGain(), f = ctx.createBiquadFilter();
    s.buffer = noiseBuffer(0.4); f.type = 'highpass'; f.frequency.value = 3000;
    env(g, t, 0.05, 0.12, 0.3); s.connect(f); f.connect(g); g.connect(master); s.start(t);
  } else if (name === 'ring') {
    for (let i = 0; i < 2; i++) for (let k = 0; k < 6; k++) {
      const o = ctx.createOscillator(), g = ctx.createGain(), tt = t + i * 0.9 + k * 0.07;
      o.type = 'sine'; o.frequency.value = k % 2 ? 1320 : 1100; env(g, tt, 0.005, 0.06, 0.06); o.connect(g); g.connect(master); o.start(tt); o.stop(tt + 0.09);
    }
  } else if (name === 'ignition') {
    const o = ctx.createOscillator(), g = ctx.createGain(); o.type = 'sawtooth';
    o.frequency.setValueAtTime(30, t); o.frequency.linearRampToValueAtTime(75, t + 0.7);
    const f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 220;
    env(g, t, 0.05, 0.3, 0.9); o.connect(f); f.connect(g); g.connect(master); o.start(t); o.stop(t + 1.1);
  }
}
