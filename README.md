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

## Unreal story runtime

`tools/unreal/Source/` is the project's C++ module (copy it to `<project>/Source`). `ACttGameMode` spawns `ACttDirector`,
which plays `Data/story_unreal.json` step by step: voice lines with subtitles, objectives, interactions at the
hot spots in `Data/hotspots_unreal.json`, fades, notes, choices. The step list is not written by hand: it is a
recorded run of the browser game (`tools/unreal/trace_canon.json`) converted by `tools/unreal/make_story.py`, so the
browser version stays the source of the script. `setup_story.py` imports the placeholder figures and sets the game mode.

Test without playing: `UnrealEditor.exe <project> /Game/CTT/Maps/L_World -game -windowed -CttAuto` runs the whole story
at high speed, writes `Saved/ctt_run.log` and a screenshot per interaction in `Saved/ctt_shots`. `-CttStart=<chapter>`
starts at a chapter. Needs VS 2022 Build Tools (MSVC 14.44), Windows SDK 22621 and the .NET Framework 4.8 SDK.
Surfaces use CC0 texture sets from [Poly Haven](https://polyhaven.com) (floor, wood, plaster, tiles, fabric, brick,
paving). `tools/blender/fetch_textures.py` downloads them to `export/textures` (about 80 MB, not in the repo); the Blender
meshes carry UVs in metres and `build_level.py` builds the textured materials from the `SURFACES` table.

Furniture comes from scanned CC0 models, also Poly Haven (sofa, armchair, tables, chairs, nightstand, pendant lamp,
sideboard, plants, picture frames, clock, street lamp; about 90 MB in `export/models`). `scan()` in `ctt_lib.py` imports a
glTF and stretches it onto the bounding box of the block model it replaces, so everything placed on or around it still
fits; without the downloads the block models are used. `build_level.py` makes their materials from the maps listed in
the manifest.

`-CttWalk` instead of `-CttAuto` walks the player up and down the stairs with real movement input and logs
`WALK OK` or `WALK FAIL` with the position where it got stuck.

Not in the Unreal version yet: free search phases (they play in a fixed order), branching on choices, the denial ending,
the car and office locations (those scenes play as voice over black), sound effects, poses and animation.
