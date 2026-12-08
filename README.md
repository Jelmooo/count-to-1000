# Count to a Thousand

A short first-person psychological thriller for the browser (about forty-five minutes). You play Lisa. Your daughter
disappeared at five and came home at eight, and you are the only one who knows the child in your house is not her.

Based on the Dutch short story *Tot duizend*. No jump scares, no monsters. Every line is voiced and subtitled.

## Play

It is a static site with no build step, but it has to be served over HTTP (ES modules do not load from `file://`):

```sh
python3 -m http.server 8000     # or: npx serve
# then open http://localhost:8000
```

Desktop browser, keyboard and mouse. WASD to move, mouse to look, **E** to interact, **Tab** for the notebook, **Esc** to pause.
The title screen has chapter links for jumping around.

## Layout

| Path | What |
| --- | --- |
| `data/script.json` | Every spoken line. Single source of truth for subtitles and voice files. |
| `js/story.js` | The game itself: one async function per chapter, read top to bottom. |
| `js/world.js` | The house, market, car and office, built from primitives. |
| `js/engine.js` | First-person controller, collision, interaction. |
| `js/audio.js` | Voice playback and all sound effects (synthesised, no sample files). |
| `js/ui.js` | Fades, cards, choices, notebook, colour grading. |
| `audio/vo/*.mp3` | One file per line id. |
| `tools/generate_voices.py` | Re-renders the voice files after a script change. |
| `docs/DESIGN.md` | Design notes: what follows the concept, what deviates and why, known weaknesses. |
| `docs/SCRIPT.md` | The script in reading order. |

## Voices

The voice files are rendered offline with [Kokoro](https://github.com/hexgrad/kokoro) (Apache-2.0), no API key needed.
To replace a voice with a real actor, drop a recording at `audio/vo/<line id>.mp3`. If a file is missing the game falls back
to the browser's speech synthesis.

Test aids: `?auto=1` runs the whole story without input or waiting, `?speed=6` fast-forwards real play.

Three.js (MIT) is vendored in `vendor/`.

## Blender assets (for the Unreal version)

`tools/blender/` builds the whole asset set procedurally in Blender 5.x (metres, Z up). Load `ctt_lib.py` into a text
datablock named `ctt_lib`, then run in order: `build_house.py`, `build_props.py`, `build_market.py`, `export_all.py`.
The export writes one FBX per prop (`SM_*`), plus assembled groups, doors and a `manifest.json` for `tools/unreal/build_level.py`. The layout matches the
browser prototype: game `(x, z, height)` is Blender `(x, -z, height)`; the market sits 60 m to the side of the house.

## Unreal level

`tools/unreal/build_level.py` runs inside Unreal Editor 5.5 (Python plugin enabled) and turns the Blender export into one
walkable level, `/Game/CTT/Maps/L_World`: house at the origin, market 60 m to the side, first-person character from
the engine's First Person template (narrowed so it fits the doors), daylight, a lamp in every room.

    UnrealEditor.exe CountToAThousand.uproject -ExecutePythonScript="tools/unreal/build_level.py"

Set `CTT_FAST=1` to skip the import and only rebuild the level. The script writes a log and reference captures next to
the project. Paths at the top of the script point at `Documents\CountToAThousand`.
