// The whole game, top to bottom, as one long async sequence per chapter.
import { THREE, camera, player, state, teleport, interactable, clearInteractables, everyFrame, keys, setForced, activeArea, areas, angDiff } from './engine.js';
import { say, bed, bedOff, allBedsOff, ticking, heartbeat, sfx, enginePitch } from './audio.js';
import { fade, cut, card, objective, proof, strike, proofs, resetProofs, choice, mood, letter, paper, clockText, moodState } from './ui.js';
import { pose, place, faceTo } from './world.js';

let W; const A = () => state.auto;
const v3 = new THREE.Vector3(), v3b = new THREE.Vector3();

// ---------- small verbs ----------
function wait(ms) { return new Promise(res => { if (A()) return setTimeout(res, 2); let t = 0; const off = everyFrame(dt => { t += dt * 1000; if (t >= ms) { off(); res(); } }); }); }
function tween(ms, fn) { return new Promise(res => { if (A()) { fn(1); return setTimeout(res, 2); } let t = 0; const off = everyFrame(dt => { t = Math.min(1, t + dt * 1000 / ms); fn(t * t * (3 - 2 * t)); if (t >= 1) { off(); res(); } }); }); }
const STOP = new URLSearchParams(location.search).get('stop');
const halt = label => STOP && label.startsWith(STOP) && (state.halted = label);
function use(obj, prompt, dist) { return new Promise(res => { if (halt(prompt)) return; if (A()) return setTimeout(res, 2); const it = interactable(obj, prompt, () => { it.remove(); res(); }, dist); }); }
function press(prompt) { return new Promise(res => { if (halt(prompt)) return; if (A()) return setTimeout(res, 2); setForced({ prompt, onUse: res }); }); }
function reach(x, z, r) { return new Promise(res => { if (A()) return setTimeout(res, 2); const ox = activeArea.ox; state.goal = { x: x + ox, z }; const off = everyFrame(() => { if (Math.hypot(player.x - ox - x, player.z - z) < r) { off(); state.goal = null; res(); } }); }); }
function until(cond, hint) { return new Promise(res => { if (A()) return setTimeout(res, 2); if (hint) state.goal = { x: hint[0] + activeArea.ox, z: hint[1] }; const off = everyFrame(() => { if (cond()) { off(); if (hint) state.goal = null; res(); } }); }); }
// resolves once the player has looked at a point for `hold` seconds (or after `timeout`)
function looking(getPos, { deg = 13, hold = 0.5, maxDist = 14, timeout = 0, cond = null } = {}) {
  return new Promise(res => {
    if (A()) return setTimeout(() => res(true), 2);
    let held = 0, total = 0; const cos = Math.cos(deg * Math.PI / 180); state.goal = { look: getPos, maxDist };
    const done = v => { off(); state.goal = null; res(v); };
    const off = everyFrame(dt => {
      total += dt; const p = getPos(); camera.getWorldDirection(v3); v3b.copy(p).sub(camera.position);
      const d = v3b.length(); v3b.normalize();
      held = (d < maxDist && v3.dot(v3b) > cos && (!cond || cond())) ? held + dt : 0;
      if (held >= hold) done(true); else if (timeout && total > timeout) done(false);
    });
  });
}
const headPos = fig => () => fig.userData.head.getWorldPosition(new THREE.Vector3());
function walk(fig, x, z, ms, y) {
  const x0 = fig.position.x, z0 = fig.position.z, y0 = fig.position.y; faceTo(fig, x, z);
  return tween(ms, t => { fig.position.set(x0 + (x - x0) * t, y === undefined ? y0 : y0 + (y - y0) * t, z0 + (z - z0) * t); });
}
function turnHead(fig, yaw, ms = 700) { const h = fig.userData.head, a = h.rotation.y; return tween(ms, t => { h.rotation.y = a + (yaw - a) * t; }); }
function free(height = 1.62, speed = 2.1) { Object.assign(player, { canMove: true, canLook: true, height, speed, sens: 1, limit: null, force: null }); }
function seated(height, yawDeg, dy = 0.8, dp = 0.5, pitch = 0) { Object.assign(player, { canMove: false, canLook: true, height, sens: 1, force: null, yaw: yawDeg * Math.PI / 180, pitch, limit: { yaw: yawDeg * Math.PI / 180, pitch, dy, dp } }); }
function hideCast() { [W.girl, W.small, W.peter, W.mother, W.psych].forEach(f => { f.visible = false; pose(f, 'stand'); }); W.rabbit.visible = false; }
function door(open, instant) { const a = W.doorPivot.rotation.y, b = open === true ? 1.75 : open === false ? 0 : open; W.doorCollider.on = b < 1.2; return instant || A() ? (W.doorPivot.rotation.y = b, Promise.resolve()) : tween(900, t => { W.doorPivot.rotation.y = a + (b - a) * t; }); }
function begin(n) { clearInteractables(); setForced(null); hideCast(); objective(''); clockText(''); letter(false); paper(''); ringing = false; allBedsOff(0.5); heartbeat(0); ensureProofs(n); if (camera.children.includes(W.girl)) camera.remove(W.girl); }

const GREY = { outdoor: 0x8d9296, vignette: 0.55, filter: 'saturate(0.3) contrast(1.05)', grade: ['#5f7fa8', 0.25], exposure: 1.25 };
const PROOFS = {
  mushrooms: ['She ate the mushrooms. Layla would have cried at the smell.', 'She ate them for me.'],
  watches: ['She watches me. When I look, she looks away.', 'She was watching to see if I would stay.'],
  sleeps: ['She sleeps with the door shut, in the dark. She never calls.', 'So that she would never wake me again.'],
  laundry: ['She folds her own clothes. Four months, and she has not cried once.', 'So that she would be no trouble.'],
  bed: ['She makes her own bed.', 'So that I would have nothing to do for her.'],
  rabbit: ['The rabbit stays on the shelf.', 'She did not think she was allowed to need him.'],
  shoes: ['Her shoes stand side by side.', 'So that there would be nothing to shout about.'],
  drawing: ['She colours inside the lines.', 'She drew the house she wanted to stay in.'],
  album: ['In every photograph, Layla is crying. This one never does.', 'She had learned what the crying cost.'],
  scar: ['The scar is there. Scars can be copied.', 'It was her scar.'],
  door: ['She sits by the front door at night.', 'She was making sure I did not leave.'],
  scarf: ['She took my scarf. She studies me.', 'She wanted something that smelled of me.'],
  essay: ['“My mama is always there.” Someone taught her that.', 'She wrote what she wished for.'],
  tallies: ['Pages of little lines, in rows of twenty-nine.', 'She was still counting.'],
  mama: ['She says “Mama” like a word in a foreign language.', 'She was not sure she was still allowed to.'],
  result: ['A result can be made to come out right.', 'It was right.'],
  oranges: ['She gave the newspaper story. She learned it.', 'She kept my secret.'],
};
const UPTO = { intro: [], day1: [], night1: ['mushrooms', 'watches'], day2: ['mushrooms', 'watches', 'sleeps'] };
UPTO.night2 = [...UPTO.day2, 'laundry', 'bed', 'rabbit', 'mama', 'scar']; UPTO.day3 = [...UPTO.night2, 'door']; UPTO.truth = [...UPTO.day3, 'scarf', 'essay', 'tallies', 'result']; UPTO.day4 = UPTO.truth; UPTO.night4 = [...UPTO.truth, 'oranges'];
let first = true;
function ensureProofs(ch) { if (!first) return; first = false; resetProofs(); UPTO[ch].forEach(k => proof(...PROOFS[k], true)); }
function addProof(k) { if (!proofs.some(p => p.text === PROOFS[k][0])) proof(...PROOFS[k]); }
const cold = () => Math.min(1, 0.1 + proofs.length * 0.06);

// Free search: find `need` of the clues, in any order. Clues can be on both floors.
async function stairs(up) { await fade(true, 450); teleport(up ? 'up' : 'ground', up ? 1.8 : 1.9, up ? 4 : 2.7, up ? -90 : 0); await fade(false, 450); }
const lines = (...ids) => async () => { for (const l of ids) await say(l); };
async function read(html, ids) { sfx('paper'); paper(html); for (const l of ids) await say(l); await press('Put it down'); paper(''); }
function hunt(title, clues, need, withStairs = false) {
  return new Promise(async res => {
    let found = 0; const show = () => objective(`${title}  ${found}/${need}`); show();
    if (A()) { for (const c of clues.slice(0, need)) { await c.run(); if (c.proof) addProof(c.proof); } objective(''); return res(); }
    const its = [], all = on => its.forEach(i => (i.on = on));
    const add = (obj, prompt, fn) => { const it = interactable(obj, prompt, async () => { all(false); objective(''); await fn(it); if (found >= need) { its.forEach(i => i.remove()); res(); } else { show(); all(true); } }, 2.4); its.push(it); };
    const clue = c => add(c.hot, c.prompt, async it => { its.splice(its.indexOf(it), 1); it.remove(); await c.run(); if (c.proof) addProof(c.proof); found++; });
    clues.filter(c => !c.up).forEach(clue);
    if (withStairs) add(W.stairsUp, 'Go upstairs', () => stairs(true));
    clues.filter(c => c.up).forEach(clue);
    if (withStairs) add(W.stairsDown, 'Go downstairs', () => stairs(false));
  });
}
let ringing = false;
async function ring() { ringing = true; while (ringing) { sfx('ring'); await wait(2600); } }
const FLYER = '<p class="missing">MISSING</p><div class="photo"></div><p class="facts"><b>Layla, 5 years old</b><br>Yellow raincoat, red boots<br>Last seen at the Saturday market</p>';
const ESSAY = '<div class="hand">My family<br>My mama is called Lisa.<br>She is always there.<br>My papa is called Peter.<br>He reads to me.</div>';
const TALLY = '<div class="tally">' + Array.from({ length: 13 }, () => '|'.repeat(29)).join('<br>') + '</div>';

// =====================================================================
const chapters = {
  async intro() {
    begin('intro'); cut(true); bed('room', 0.12); await wait(1200);
    await say('e_intro1'); await say('e_intro2', { gap: 900 }); await say('e_intro3', { gap: 1200 });
  },

  async day1() {
    begin('day1'); cut(true); await card('Day One', 'Four months after she came home');
    W.plates.forEach(p => (p.visible = false)); W.food.forEach(f => (f.visible = false)); W.fork.visible = false; W.drawing.visible = false; W.ash.visible = false; W.blanket.visible = false; W.envelope.visible = false;
    mood({ cold: cold(), on: [] }); bed('room', 0.14); ticking(0.012);
    teleport('ground', 1.7, 1.6, 180, -10); free();
    await fade(false, 2000);
    await say('e_a_home');
    objective('The box in the hall');
    await use(W.flyersHot, 'Take out a flyer'); objective('');
    await read(FLYER, ['e_a_flyers1', 'e_a_flyers2']);
    objective('The kitchen doorframe');
    await use(W.marksHot, 'Look at the pencil marks', 2.0); objective('');
    await say('e_a_marks1'); await say('e_a_marks2'); sfx('thread'); await say('e_a_marks3', { gap: 900 }); await say('e_a_listen', { gap: 900 });
    await fade(true); await card('Evening', '', 1600);
    const on = [W.kitchenLamp, W.hallLamp, W.livingLamp];
    mood({ dusk: true, cold: cold(), on }); bed('room', 0.14); ticking(0.012);
    teleport('ground', 5.3, 6.5, -150, -22); free();
    W.plates.forEach(p => (p.visible = false)); W.food.forEach(f => (f.visible = false)); W.fork.visible = false; W.drawing.visible = false; W.ash.visible = false; W.blanket.visible = false; W.envelope.visible = false;
    place(W.peter, W.ground, 7.5, 5.8, -90); pose(W.peter, 'sit');
    await fade(false, 2000);
    objective('Finish the dinner');
    await use(W.panHot, 'Stir the mushrooms'); objective('');
    await say('e_d1_cook');
    W.plates.forEach(p => (p.visible = true)); W.food[1].visible = W.food[2].visible = true;
    await say('t_d1_smell');
    place(W.girl, W.ground, 3.3, 5.6, 90); await walk(W.girl, 5.5, 5.0, 2600); await walk(W.girl, 6.5, 5.12, 1200);
    W.girl.rotation.y = 0; pose(W.girl, 'sit');
    objective('Serve her');
    await use(W.girlPlateHot, 'Serve her the mushrooms'); objective(''); W.food[0].visible = true;
    await say('e_d1_started');
    for (let i = 0; i < 3; i++) { await tween(600, t => (W.girl.userData.head.rotation.x = 0.35 * t)); await tween(600, t => (W.girl.userData.head.rotation.x = 0.35 * (1 - t))); }
    W.food[0].visible = false; W.fork.visible = true;
    await say('e_d1_eats'); await say('n_d1_leave'); await say('t_d1_ofcourse');
    pose(W.girl, 'stand'); W.girl.position.set(5.9, 0, 5.0); await walk(W.girl, 3.4, 5.5, 2600); await walk(W.girl, 2.2, 5.2, 900); W.girl.visible = false;
    addProof('mushrooms'); mood({ dusk: true, cold: cold(), on });
    await say('e_d1_say'); await say('t_d1_changed'); sfx('thread'); await say('e_d1_opposite');
    objective('Clear the table');
    await use(W.tableHot, 'Clear the plates'); W.plates.forEach(p => (p.visible = false)); W.food.forEach(f => (f.visible = false)); W.fork.visible = false;
    await use(W.sinkHot, 'Leave them in the sink');
    objective('Go upstairs');
    place(W.girl, W.ground, 0.6, 5.42, 115, 1.2);
    const up = use(W.stairsUp, 'Go upstairs');
    const seen = looking(headPos(W.girl), { deg: 12, hold: 0.45, cond: () => player.x < 3.1 });
    await Promise.race([seen, up.then(() => 'up')]).then(async r => {
      if (r === 'up') return;
      await turnHead(W.girl, 1.3, 500); await wait(500);
      await walk(W.girl, 0.6, 7.4, 2400, 2.5); W.girl.visible = false;
      await say('e_d1_watches'); await say('e_d1_away'); addProof('watches');
      await up;
    });
    addProof('watches');
    await fade(true);
  },

  async night1() {
    begin('night1'); cut(true); await card('Night', '', 1800);
    mood({ night: true, cold: cold(), on: [] }); bed('night', 0.16); ticking(0.02);
    teleport('up', 6.5, 4.45, 0); free(1.62, 1.6); door(false, true);
    place(W.girl, W.up, 8.32, 0.75, -90, 0.5); pose(W.girl, 'lie'); W.girl.userData.eyeMat.color.set(0x4a5058);
    await fade(false, 2500);
    await say('e_n1_noor');
    objective('Look in on her');
    await use(W.door, 'Open her door', 2.0); sfx('click'); await door(true); objective('');
    await say('e_n1_shut');
    await looking(headPos(W.girl), { deg: 16, hold: 0.8, maxDist: 4.2 });
    await wait(900); await say('e_n1_dark'); addProof('sleeps');
    objective('Go back to bed');
    await until(() => player.z > 5.4, [6.5, 6.2]); objective('');
    W.girl.userData.eyeMat.color.set(0x1c1a18);
    await fade(true);
  },

  async day2() {
    begin('day2'); cut(true); await card('Day Two');
    mood({ cold: cold(), on: [W.livingLamp] }); bed('room', 0.14); ticking(0.014);
    teleport('ground', 4.6, 2.5, -75, -5); free();
    place(W.mother, W.ground, 6.75, 0.72, 0); pose(W.mother, 'sitlow');
    place(W.girl, W.ground, 6.3, 1.45, 150);
    W.ground.group.add(W.rabbit); W.rabbit.position.set(6.7, 0.75, 1.02); W.rabbit.rotation.set(0, 0, 0); W.rabbit.visible = true;
    await fade(false, 2000);
    await say('m_d2_rabbit');
    await tween(900, t => W.rabbit.position.set(6.7 - 0.3 * t, 0.75 - 0.05 * t, 1.02 + 0.3 * t));
    await say('n_d2_thanks'); await wait(500);
    W.mother.userData.head.rotation.y = -0.9; await say('m_d2_miracle');
    W.rabbit.visible = false; await walk(W.girl, 4.2, 1.6, 1800); await walk(W.girl, 2.4, 2.0, 1200); W.girl.visible = false; W.rabbit.visible = true;
    W.up.group.add(W.rabbit); W.rabbit.position.set(9.84, 1.51, 2.2); W.rabbit.rotation.y = -Math.PI / 2;
    W.clothes.visible = true; W.brush.visible = true; W.drawing.visible = true; door(true, true);
    await say('e_c_start');
    await hunt('Find proof that she is not Layla', [
      { hot: W.shoesHot, prompt: 'Look at her shoes', run: lines('e_c_shoes'), proof: 'shoes' },
      { hot: W.drawingHot, prompt: 'Look at the drawing', run: lines('e_c_drawing'), proof: 'drawing' },
      { hot: W.albumHot, prompt: 'Open the photo album', run: lines('e_c_album1', 'e_c_album2'), proof: 'album' },
      { up: true, hot: W.clothesHot, prompt: 'Look at her laundry', run: lines('e_d2_cried', 'e_d2_folds'), proof: 'laundry' },
      { up: true, hot: W.laylaBedHot, prompt: 'Look at her bed', run: lines('e_c_bed'), proof: 'bed' },
      { up: true, hot: W.rabbitHot, prompt: 'Look at the rabbit', run: lines('e_c_rabbit'), proof: 'rabbit' },
    ], 3, true);
    await say('e_c_enough'); mood({ cold: cold(), on: [W.livingLamp] });
    // wherever you are, she is in the nearest doorway
    const spots = activeArea.name === 'up' ? [[6.5, 3.2], [3.4, 4.0]] : [[3.3, 5.6], [3.3, 1.6]];
    const px = player.x - activeArea.ox, far = spots.sort((a, b) => Math.hypot(b[0] - px, b[1] - player.z) - Math.hypot(a[0] - px, a[1] - player.z))[0];
    place(W.girl, activeArea, far[0], far[1], 0); faceTo(W.girl, px, player.z);
    await say('n_d2_mama'); sfx('thread'); await say('e_d2_mama'); addProof('mama');
    await looking(headPos(W.girl), { hold: 0.4, timeout: 5 });
    await turnHead(W.girl, 1.2, 500); await wait(600); W.girl.visible = false;
    await wait(800); await fade(true);
    // the psychologist
    hideCast(); await card('That week', 'Dr. Vermeer, two o’clock', 2200);
    mood({ cold: cold(), on: [W.officeLamp] }); bed('room', 0.1); ticking(0.03);
    teleport('office', 2.5, 2.95, 0); seated(1.2, 0, 0.9, 0.45);
    place(W.psych, W.office, 2.5, 1.15, 0); pose(W.psych, 'sit');
    await fade(false, 1500);
    await say('p_d2_tell'); await say('e_d2_hundred', { gap: 100 });
    await fade(true, 350);
    await chapters.lie();
    hideCast(); mood({ cold: cold(), on: [W.officeLamp] }); bed('room', 0.1); ticking(0.03);
    teleport('office', 2.5, 2.95, 0); seated(1.2, 0, 0.9, 0.45);
    place(W.psych, W.office, 2.5, 1.15, 0); pose(W.psych, 'sit');
    await fade(false, 500);
    await say('p_d2_grief');
    await press('Nod');
    player.limit = null; player.canLook = false; const p0 = player.pitch;
    for (let i = 0; i < 2; i++) { await tween(380, t => (player.pitch = p0 - 0.16 * t)); await tween(380, t => (player.pitch = p0 - 0.16 * (1 - t))); }
    player.canLook = true;
    await say('e_d2_nod'); await fade(true);
    // evening
    hideCast(); await card('Evening', '', 1600);
    mood({ dusk: true, cold: cold(), on: [W.landingLamp, W.laylaLamp] }); bed('room', 0.12); ticking(0.014);
    teleport('up', 1.8, 4, -90); free(); door(0.45, true);
    place(W.peter, W.up, 8.6, 1.75, 180); pose(W.peter, 'sitlow');
    place(W.girl, W.up, 8.32, 0.75, -90, 0.5); pose(W.girl, 'lie');
    await fade(false, 1500);
    await reach(6.4, 3.7, 1.3);
    await say('t_d2_reads', { volume: 0.6 }); await say('e_d2_thomas');
    await door(true); pose(W.peter, 'stand'); place(W.peter, W.up, 6.5, 3.25, 0); faceTo(W.peter, player.x - 100, player.z);
    await say('t_h_turn'); await say('e_h_asked');
    await walk(W.peter, 6.5, 5.7, 1800); W.peter.visible = false;
    place(W.girl, W.up, 7.7, 1.75, -90); pose(W.girl, 'sitlow'); W.girl.userData.hips.position.y = 0.3;
    objective('Do her hair');
    await use(W.hairHot, 'Sit down behind her', 2.6); objective('');
    await fade(true, 400); teleport('up', 8.45, 1.75, 90); seated(1.0, 90, 0.5, 0.35, -0.42); await fade(false, 400);
    const strokes = [['e_h_1'], ['e_h_2'], ['e_h_3'], ['e_h_scar1', 'e_h_scar2']];
    for (const st of strokes) {
      await press('Brush her hair'); sfx('paper');
      const p0 = player.pitch; await tween(450, t => (player.pitch = p0 - 0.06 * Math.sin(t * Math.PI)));
      for (const l of st) await say(l);
    }
    sfx('thread'); await say('e_h_scar3'); addProof('scar');
    await wait(600); await say('n_h_thanks'); await say('e_h_out');
    await fade(true, 800); pose(W.girl, 'lie'); place(W.girl, W.up, 8.32, 0.75, -90, 0.5);
    teleport('up', 6.5, 4.2, 60, -5); free(); await fade(false, 800);
    objective('The bathroom');
    await use(W.brushHot, 'Take her toothbrush'); W.brush.visible = false; objective('');
    await say('e_d2_brush');
    await fade(true);
  },

  async night2() {
    begin('night2'); cut(true); await card('Night', '', 1800);
    mood({ night: true, cold: cold(), on: [] }); bed('night', 0.16); ticking(0.02);
    teleport('up', 8.3, 5.42, 90, 0); free(1.62, 1.6); door(true, true);
    await fade(false, 2500); await say('e_m_awake');
    objective('Go downstairs'); await use(W.stairsDown, 'Go downstairs'); objective('');
    await fade(true, 500); teleport('ground', 1.9, 2.3, 0, -5);
    place(W.girl, W.ground, 0.62, 3.95, 180); pose(W.girl, 'sitlow'); W.girl.userData.eyeMat.color.set(0x4a5058);
    await fade(false, 900); await say('e_m_stairs');
    await looking(headPos(W.girl), { hold: 0.5, timeout: 20, cond: () => player.x < 3.1 });
    await say('e_m_what'); await turnHead(W.girl, 0.9, 600); await say('n_m_nothing'); await say('e_m_bed'); await say('n_m_yes');
    pose(W.girl, 'stand'); W.girl.position.set(0.6, 0.4, 4.1); await walk(W.girl, 0.6, 7.4, 2600, 2.5); W.girl.visible = false;
    await say('e_m_door'); addProof('door');
    objective('Go back to bed'); await use(W.stairsUp, 'Go upstairs'); objective('');
    await fade(true, 500); teleport('up', 1.8, 4, -90); door(false, true);
    place(W.girl, W.up, 8.32, 0.75, -90, 0.5); pose(W.girl, 'lie');
    await fade(false, 700);
    await reach(6.5, 3.8, 1.2); await say('e_m_choice');
    if (await choice(['Go in.', 'Go back to bed.'], 0) === 0) {
      await fade(true, 600); door(true, true); teleport('up', 8.5, 1.9, 150); seated(1.5, 150, 0.5, 0.4, -0.5); await fade(false, 800);
      await say('e_m_tuck1', { gap: 900 }); await say('e_m_tuck2', { gap: 1200 }); state.doubt = (state.doubt || 0) + 1;
    } else { await say('e_m_go1', { gap: 900 }); await say('e_m_go2', { gap: 1200 }); }
    W.girl.userData.eyeMat.color.set(0x1c1a18);
    await fade(true);
  },

  // Flashback 1: the version everyone knows.
  async lie() {
    hideCast(); allBedsOff(0.3); ticking(0);
    mood({ outdoor: 0xb9b6ad, grade: ['#d9b070', 0.4], vignette: 0.35, exposure: 1.1 }); bed('market', 0.3, 0.5);
    teleport('market', 20, 15.25, 0, -8); free();
    place(W.small, W.market, 22.6, 16.42, 0); pose(W.small, 'sitlow'); W.small.userData.hips.position.y = 0.5;
    await fade(false, 500);
    objective('Pay for the oranges');
    await use(W.orangesHot, 'Pay for the oranges', 2.6); objective('');
    player.canMove = false; player.canLook = false; player.force = { yaw: Math.atan2(-(20 + 200 - player.x), -(14 - player.z)), pitch: -0.42, k: 3 };
    await say('e_f1_turn'); W.small.visible = false;
    await wait(4200);
    free(); objective('Turn around');
    await looking(() => v3.set(222.6, 0.7, 16.4).clone(), { deg: 16, hold: 0.5 }); objective('');
    await wait(1400); bedOff('market', 2.5);
    await say('e_f1_ten');
    await fade(true, 500);
  },

  async day3() {
    begin('day3'); cut(true); await card('Day Three', 'Tuesday');
    mood({ cold: cold(), on: [] }); bed('room', 0.14); ticking(0.018);
    W.envelope.visible = false; W.ash.visible = false; W.flame.visible = false; W.blanket.visible = false; W.drawing.visible = false; W.scarf.visible = false; W.clothes.visible = true;
    teleport('up', 1.8, 4, -90); free(); door(true, true);
    await fade(false, 2000);
    await say('e_r_start');
    objective('Her room'); await reach(7, 2.1, 1.3); objective(''); await say('e_r_guilt');
    await hunt('Search her room', [
      { up: true, hot: W.pillowHot, prompt: 'Lift the pillow', run: async () => { W.scarf.visible = true; await say('e_r_scarf1'); sfx('thread'); await say('e_r_scarf2'); }, proof: 'scarf' },
      { up: true, hot: W.deskHot, prompt: 'Open her school book', run: () => read(ESSAY, ['e_r_essay1', 'e_r_essay2']), proof: 'essay' },
      { up: true, hot: W.boxHot, prompt: 'Look under the bed', run: () => read(TALLY, ['e_r_box1', 'e_r_box2', 'e_r_box3']), proof: 'tallies' },
    ], 3);
    W.scarf.visible = false; await say('e_r_done'); mood({ cold: cold(), on: [] });
    sfx('thud'); await wait(700); objective('The post');
    await use(W.stairsDown, 'Go downstairs'); objective('');
    await fade(true, 500); teleport('ground', 1.9, 2.7, 10, -20); W.envelope.visible = true; await fade(false, 500);
    await say('e_d3_tuesday');
    await use(W.envelopeHot, 'Pick up the envelope'); W.envelope.visible = false; sfx('paper');
    letter(true); await say('e_d3_result'); await press('Put it down'); letter(false);
    sfx('thread'); await say('e_d3_mistakes');
    addProof('result'); mood({ cold: cold(), on: [] });
    ring(); objective('The phone');
    await use(W.phoneHot, 'Answer'); ringing = false; objective(''); sfx('click');
    await say('o_p_hello'); await say('o_p_woman'); await say('e_p_and');
    await say('o_p_bench', { gap: 200 }); heartbeat(90, 0.4); await wait(2200);
    await say('o_p_would'); await say('e_p_yes', { gap: 900 }); heartbeat(0);
    await say('o_p_settling'); await say('e_p_perfect'); sfx('click'); await wait(900); await say('e_p_after');
    objective('Burn it');
    await use(W.drawerHot, 'Take the lighter'); sfx('click');
    await use(W.sinkHot, 'Burn the letter'); objective('');
    sfx('lighter'); W.flame.visible = true; bed('fire', 0.14, 0.4);
    place(W.girl, W.ground, 3.3, 5.62, 90); faceTo(W.girl, 8.2, 7.2);
    const off = everyFrame((dt, t) => { W.flameLight.intensity = 3 + Math.sin(t * 23) * 0.8 + Math.sin(t * 7.1) * 0.6; W.flame.scale.y = 1 + Math.sin(t * 17) * 0.15; });
    await wait(4200); off(); W.flame.visible = false; W.flameLight.intensity = 0; bedOff('fire', 0.6); W.ash.visible = true;
    await use(W.sinkHot, 'Run the tap'); bed('tap', 0.1, 0.2); await wait(2200); bedOff('tap', 0.4); W.ash.scale.set(0.09, 0.012, 0.05);
    // she saw. Nobody says so.
    await looking(headPos(W.girl), { hold: 0.5, timeout: 14 });
    await wait(700); await turnHead(W.girl, -1.2, 500); await walk(W.girl, 2.0, 5.0, 1300); W.girl.visible = false;
    await wait(1200); await fade(true);
    // Peter finds the ash
    hideCast(); await card('Evening', '', 1600);
    const on = [W.kitchenLamp]; mood({ dusk: true, cold: cold(), on });
    teleport('ground', 4.5, 5.6, -100, -3); seated(1.62, -100, 0.7, 0.4);
    place(W.peter, W.ground, 8.2, 6.95, 0);
    await fade(false, 1500); await wait(1200);
    faceTo(W.peter, 4.5, 5.6);
    await say('t_d3_ash');
    await choice(['“Nothing.”', '“A letter.”', '(Say nothing.)']);
    await wait(900); await say('t_d3_ash2'); await wait(600); await fade(true);
    mood({ night: true, cold: cold(), on: [] }); bed('night', 0.14);
    teleport('ground', 3.7, 1.6, -80, -8); seated(1.62, -80, 0.6, 0.35);
    place(W.peter, W.ground, 6.35, 0.62, 90, 0.48); pose(W.peter, 'lie'); W.blanket.visible = true;
    await fade(false, 1500); await say('e_d3_couch'); await wait(1200); await fade(true);
    // three in the morning: the argument with herself
    mood({ night: true, cold: cold(), on: [W.kitchenLamp] }); W.drawing.visible = true;
    teleport('ground', 6.5, 6.4, 0); seated(1.2, 0, 0.6, 0.35, -0.4);
    await fade(false, 1500); await say('e_k_sit', { gap: 900 });
    const doubt = async (opts, a, b) => { if (await choice(opts, 0) === 0) await say(a, { gap: 900 }); else { state.doubt = (state.doubt || 0) + 1; await b(); } };
    await doubt(['It is not her.', 'What if it is her?'], 'e_k_1a', async () => { await say('e_k_1b', { gap: 0 }); sfx('snap'); await say('e_k_no', { gap: 1200 }); });
    await doubt(['A mother knows her own child.', 'A mother would not need proof.'], 'e_k_2a', () => say('e_k_2b', { gap: 900 }));
    await doubt(['Peter is blind with happiness.', 'Peter has never once doubted her.'], 'e_k_3a', () => say('e_k_3b', { gap: 900 }));
    sfx('thread'); await say('e_k_end', { gap: 1500 }); W.drawing.visible = false; await fade(true);
    // morning
    hideCast(); W.blanket.visible = false; mood({ cold: cold(), on: [] }); bedOff('night'); bed('room', 0.14);
    teleport('ground', 4.5, 5.6, -100, -3); seated(1.62, -100, 0.7, 0.4);
    place(W.peter, W.ground, 6.9, 6.95, 0);
    await fade(false, 1500); await wait(1500);
    await say('t_d3_forgive'); await wait(1200);
    sfx('thread'); await say('e_d3_test1'); await say('e_d3_test2', { gap: 900 });
    await fade(true, 2000);
    await say('e_d3_story', { gap: 1100 }); await say('e_d3_nottrue', { gap: 1400 });
  },

  // Flashback 2: what happened.
  async truth() {
    begin('truth'); cut(true); ticking(0);
    mood(GREY); bed('market', 0.34);
    teleport('market', 11.2, 22.6, 115, -14); free(1.62, 1.9);
    place(W.small, W.market, 10.2, 23.0, 0); faceTo(W.small, 11.2, 22.6);
    await fade(false, 2500);
    sfx('thread'); await say('e_f2_screamed'); sfx('thread'); await say('e_f2_abroad'); sfx('thread');
    await say('e_f2_thread', { gap: 100 }); sfx('snap'); bed('market', 0.12, 0.3); await wait(1500);
    await use(W.benchFishHot, 'Put her on the bench', 3.2);
    place(W.small, W.market, 9, 23.62, 0); pose(W.small, 'sitlow'); W.small.userData.hips.position.y = 0.5;
    await wait(700);
    await choice(['“Count to a thousand. Mummy will be right back.”']);
    await say('e_f2_count'); ticking(0.09);
    objective('Walk to the car');
    const track = everyFrame(() => { const h = W.small.userData.head; h.rotation.y = Math.max(-1.5, Math.min(1.5, Math.atan2(player.x - 200 - 9, player.z - 23.62))); });
    const getIn = use(W.carHot, 'Get in', 2.6);
    await Promise.race([until(() => Math.hypot(player.x - 209, player.z - 23.6) > 6, [20, 27]), getIn]);
    await say('e_f2_walked'); await getIn; track(); objective('');
    await fade(true, 800);
    // the car
    hideCast(); bedOff('market', 1); mood(GREY);
    teleport('car', -0.36, 0, 0, -4); seated(1.2, 0, 1.3, 0.5, -0.07); W.roundabout.position.z = -400;
    await fade(false, 800);
    await use(W.keyHot, 'Turn the key', 1.6); sfx('ignition'); await wait(700); bed('engine', 0.2);
    let minutes = 0, v = 0, lock = false, said = false;
    const clock = () => { const m = 41 + Math.floor(minutes); clockText(`${m >= 60 ? 11 : 10}:${String(m % 60).padStart(2, '0')}`); };
    clock(); objective('Hold W to drive');
    const drive = everyFrame(dt => {
      const want = !lock && (keys.KeyW || keys.ArrowUp) ? 1 : 0;
      v += (want - v) * Math.min(1, dt * (want ? 0.9 : 1.8)); enginePitch(v);
      minutes = Math.min(minutes + v * dt / 2.3, lock ? minutes : 99); clock();
      const dz = v * 24 * dt;
      for (const d of W.dashes) { d.position.z += dz; if (d.position.z > 6) d.position.z -= 216; }
      for (const p of W.posts) { p.position.z += dz; if (p.position.z > 8) p.position.z -= 208; }
      if (W.roundabout.position.z > -399) W.roundabout.position.z = Math.min(-17, W.roundabout.position.z + dz);
      W.wheel.rotation.z = Math.sin(state.time * 0.7) * 0.05 * v;
      if (v > 0.3) objective('');
    });
    if (A()) minutes = 11;
    await until(() => minutes >= 1.5); const drove = say('e_f2_drove');
    await until(() => minutes >= 8.6); W.roundabout.position.z = -85;
    await until(() => minutes >= 11); lock = true; minutes = 11; await drove;
    await say('e_f2_round'); await press('Turn back');
    await fade(true, 500); W.roundabout.position.z = -400; await wait(300); await fade(false, 500);
    lock = false; if (A()) minutes = 22;
    await until(() => minutes >= 22); lock = true; minutes = 22; clock();
    await wait(1200); await say('e_f2_22'); drive(); bedOff('engine', 1.5);
    await fade(true, 1000); clockText('');
    // back
    mood(GREY); bed('market', 0.12);
    teleport('market', 31.2, 30.6, 70, 0); free(1.62, 2.6);
    await fade(false, 1000); objective('Go back to her');
    await reach(9, 23.6, 4.2); objective(''); ticking(0); bedOff('market', 2);
    await wait(1800); await say('e_f2_empty', { gap: 1500 }); await say('e_f2_noone', { gap: 1200 });
    await fade(true, 2500);
  },

  async day4() {
    begin('day4'); cut(true); await card('Day Four');
    mood({ cold: cold(), on: [] }); bed('room', 0.14); ticking(0.022);
    teleport('ground', 4.7, 6.9, -110, -6); free();
    W.drawing.visible = true; W.ash.visible = false; W.envelope.visible = false; W.blanket.visible = false;
    place(W.girl, W.ground, 6.5, 5.12, 0); pose(W.girl, 'sit'); W.girl.userData.head.rotation.x = 0.4;
    place(W.peter, W.ground, 3.35, 5.6, 90);
    await fade(false, 2000);
    await say('t_d4_shop'); await walk(W.peter, 1.6, 4.2, 1500); await walk(W.peter, 1.5, 0.8, 2200); W.peter.visible = false; sfx('door');
    objective('Sit down with her');
    await use(W.seatHot, 'Sit down opposite her', 2.4); objective('');
    await fade(true, 400); teleport('ground', 6.5, 6.4, 0, -6); seated(1.2, 0, 0.75, 0.45, -0.1); await fade(false, 400);
    let asked = false, drew = false;
    while (!asked) {
      const opts = drew ? ['“Do you remember where Mummy was, when you were taken?”'] : ['“What are you drawing?”', '“Do you remember where Mummy was, when you were taken?”'];
      const c = await choice(opts);
      if (!drew && c === 0) { drew = true; await say('e_d4_draw'); await tween(500, t => (W.girl.userData.head.rotation.x = 0.4 - 0.3 * t)); await say('n_d4_house'); await say('e_d4_whose'); await say('n_d4_ours'); await tween(500, t => (W.girl.userData.head.rotation.x = 0.1 + 0.3 * t)); }
      else asked = true;
    }
    heartbeat(92, 0.5); ticking(0.05);
    await say('e_d4_ask');
    const hx = W.girl.userData.head.rotation.x; await tween(900, t => (W.girl.userData.head.rotation.x = hx * (1 - t)));
    await wait(5200);
    await say('n_d4_oranges', { gap: 900 });
    heartbeat(64, 0.4); ticking(0);
    mood({ cold: 0.35, on: [], vignette: 0.05, exposure: 1.25 });
    await say('e_d4_relief1'); heartbeat(52, 0.25); await say('e_d4_relief2'); heartbeat(0); addProof('oranges'); await say('e_d4_relief3', { gap: 1500 });
    await fade(true, 2500);
  },

  async night4() {
    begin('night4'); cut(true); await wait(1500);
    mood({ night: true, cold: 1, on: [], vignette: 0.95 }); bed('night', 0.16); ticking(0.03);
    teleport('up', 8.95, 6.25, 0); door(true, true);
    Object.assign(player, { canMove: false, canLook: true, height: 0.74, sens: 0.12, force: null, yaw: 0.05, pitch: 0.22, limit: { yaw: 0.05, pitch: 0.24, dy: 0.2, dp: 0.14 } });
    place(W.girl, W.up, 8.95, 5.45, 0); W.girl.userData.eyeMat.color.set(0x4a5058); W.girl.userData.head.rotation.x = 0.25;
    await say('e_n4_wake');
    await fade(false, 4000);
    await say('e_n4_pj', { gap: 900 });
    await say('n_n4_right', { gap: 1200 }); await say('e_n4_cant', { gap: 900 });
    await say('n_n4_told', { gap: 1800 });
    await say('n_n4_count', { gap: 700 }); ticking(0); await say('n_n4_lady', { gap: 1500 });
    pose(W.girl, 'sleeves'); W.girl.userData.head.rotation.x = 0.45; await wait(900);
    await say('n_n4_eat', { gap: 600 }); await wait(1200);
    await say('n_n4_stay', { gap: 2500 });
    await say('e_n4_prayed', { gap: 900 }); await say('e_n4_stranger', { gap: 1500 });
    mood({ night: true, cold: 0.5, on: [], vignette: 0.8 });
    await press('Lift her');
    await fade(true, 600);
    teleport('up', 8.3, 5.42, 90, -20); free(1.46, 1.05);
    pose(W.girl, 'stand'); camera.add(W.girl); W.girl.rotation.set(0, 0, -Math.PI / 2 + 0.12); W.girl.position.set(-0.58, -0.5, -0.5);
    await fade(false, 900);
    objective('Carry her to her bed');
    const vo = (async () => { await say('e_n4_lift', { gap: 900 }); await say('e_n4_proof', { gap: 600 }); await say('e_n4_watch'); })();
    const strikes = (async () => { await wait(6000); for (let i = 0; i < proofs.length; i++) { strike(i); await wait(1900); } })();
    await use(W.laylaBedHot, 'Lay her down', 2.6); objective('');
    await fade(true, 600);
    camera.remove(W.girl); W.girl.rotation.set(0, 0, 0); place(W.girl, W.up, 8.32, 0.75, -90, 0.5); pose(W.girl, 'lie');
    teleport('up', 8.6, 1.9, 150, -30); free(1.62, 1.3);
    await fade(false, 900);
    await vo; await strikes;
    const ending = A() ? (new URLSearchParams(location.search).get('ending') || 'light')
      : await Promise.race([use(W.switchHot, 'Turn on the light', 2.2).then(() => 'light'), use(W.door, 'Close her door', 2.0).then(() => 'deny')]);
    clearInteractables();
    if (ending === 'light') {
      sfx('switch'); mood({ night: true, warm: true, on: [W.landingLamp], vignette: 0.35 });
      player.canMove = false;
      await wait(1400); await say('e_end_door', { gap: 500 }); await say('e_end_light', { gap: 1800 });
      cut(true); allBedsOff(0.1); await wait(2600);
      await say('e_end_not', { gap: 3000 });
    } else {
      proofs.forEach(p => (p.struck = false));
      await door(false); sfx('door'); mood({ night: true, cold: 1, on: [], vignette: 1 });
      player.canMove = false;
      await say('e_den_door', { gap: 1200 }); await fade(true, 3000);
      await say('e_den_taught', { gap: 900 }); await say('e_den_test', { gap: 2500 });
    }
    allBedsOff(1); await card('Count to a Thousand', ending === 'light' ? '' : 'There is another ending.', 5000);
  },
};

const ORDER = ['intro', 'day1', 'night1', 'day2', 'night2', 'day3', 'truth', 'day4', 'night4'];
export async function run(world, from = 'intro') {
  W = world; state.world = world;
  for (let i = Math.max(0, ORDER.indexOf(from)); i < ORDER.length; i++) { state.chapter = ORDER[i]; await chapters[ORDER[i]](); }
  state.chapter = 'done';
}
