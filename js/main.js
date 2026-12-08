import { start, state, lock, player, THREE } from './engine.js';
import { buildWorld } from './world.js';
import { loadScript, initAudio, opts } from './audio.js';
import { run } from './story.js';

const q = new URLSearchParams(location.search);
state.auto = q.has('auto');
const world = buildWorld(); state.world = world;
start();
const ready = loadScript();
window.__game = { state, player, world, THREE };

let begun = false;
async function begin(chapter) {
  // The Begin button keeps keyboard focus after the title fades, so Space or
  // Enter would press it again and start a second story on top of the first.
  if (begun) return;
  begun = true;
  opts.subtitles = document.getElementById('opt-subs').checked;
  if (document.activeElement && document.activeElement.blur) document.activeElement.blur();
  document.querySelectorAll('#title button, #title a, #title input').forEach(el => { el.tabIndex = -1; if ('disabled' in el) el.disabled = true; });
  await ready;
  initAudio(); state.started = true; if (!state.auto) lock();
  document.getElementById('title').classList.add('off');
  try { await run(world, chapter); } catch (e) { console.error(e); state.error = String(e && e.stack || e); return; }
  if (!state.auto) { document.exitPointerLock(); setTimeout(() => { try { location.reload(); } catch (e) {} }, 1500); }
}
document.getElementById('start').addEventListener('click', () => begin('intro'));
document.querySelectorAll('.chapters a').forEach(a => a.addEventListener('click', () => begin(a.dataset.ch)));
if (state.auto) begin(q.get('start') || 'intro');
