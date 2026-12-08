"""Downloads the CC0 texture sets and scanned models the Unreal materials use from Poly Haven (polyhaven.com, CC0) into export/textures/<id>/
as diff.jpg, nor.jpg (DirectX normal) and arm.jpg (AO, roughness, metal), and writes export/textures/textures.json with each
set's real-world size and average brightness. Runs in Blender; the download happens in a thread, so call it again until
result["pending"] is empty."""
import bpy, os, json, threading, urllib.request
import numpy as np
TEX = r"C:\Users\jelme\Documents\CountToAThousand\export\textures"
SETS = ["laminate_floor_02", "oak_veneer_01", "painted_plaster_wall", "granite_tile", "poly_wool_herringbone",
        "red_brick_03", "brick_pavement_02"]
MODELS = ["Sofa_01", "modern_arm_chair_01", "modern_coffee_table_01", "WoodenTable_01", "painted_wooden_chair_01", "painted_wooden_nightstand",
          "modern_ceiling_lamp_01", "cardboard_box_01", "modern_wooden_cabinet", "potted_plant_02", "potted_plant_04", "potted_plant_01",
          "hanging_picture_frame_02", "hanging_picture_frame_03", "wall_clock", "alarm_clock_01", "street_lamp_01"]
MDIR = os.path.join(os.path.dirname(TEX), "models")   # export/models/<id>/<id>.gltf with its .bin and textures/
RES = "2k"
UA = {"User-Agent": "count-to-a-thousand-scene-builder/1.0"}
def _get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read()

def _download():
    for s in SETS:
        d = os.path.join(TEX, s); os.makedirs(d, exist_ok=True)
        try:
            files = json.loads(_get("https://api.polyhaven.com/files/" + s))
            for key, out in (("Diffuse", "diff.jpg"), ("nor_dx", "nor.jpg"), ("arm", "arm.jpg")):
                p = os.path.join(d, out)
                if not os.path.exists(p):
                    data = _get(files[key][RES]["jpg"]["url"])
                    with open(p + ".part", "wb") as f: f.write(data)
                    os.replace(p + ".part", p)
            if not os.path.exists(os.path.join(d, "info.json")):
                with open(os.path.join(d, "info.json"), "wb") as f: f.write(_get("https://api.polyhaven.com/info/" + s))
        except Exception as e:
            with open(os.path.join(d, "error.txt"), "w") as f: f.write(repr(e))

def _download_models():
    for m in MODELS:
        d = os.path.join(MDIR, m); os.makedirs(d, exist_ok=True)
        try:
            g = json.loads(_get("https://api.polyhaven.com/files/" + m))["gltf"][RES]["gltf"]
            todo = [(rel, v["url"]) for rel, v in g.get("include", {}).items()] + [(m + ".gltf", g["url"])]   # the .gltf last: it marks the set complete
            for rel, url in todo:
                p = os.path.join(d, *rel.split("/")); os.makedirs(os.path.dirname(p), exist_ok=True)
                if not os.path.exists(p):
                    data = _get(url)
                    with open(p + ".part", "wb") as f: f.write(data)
                    os.replace(p + ".part", p)
        except Exception as e:
            with open(os.path.join(d, "error.txt"), "w") as f: f.write(repr(e))

def _missing_models(): return [m for m in MODELS if not os.path.exists(os.path.join(MDIR, m, m + ".gltf"))]

def _missing(): return [s for s in SETS if not all(os.path.exists(os.path.join(TEX, s, f)) for f in ("diff.jpg", "nor.jpg", "arm.jpg", "info.json"))]

pending = _missing(); pending_models = _missing_models()
if (pending or pending_models) and not any(t.name == "ctt_tex" and t.is_alive() for t in threading.enumerate()):
    threading.Thread(target=lambda: (_download(), _download_models()), name="ctt_tex", daemon=True).start()
if not pending:
    meta = {}
    for s in SETS:
        info = json.load(open(os.path.join(TEX, s, "info.json")))
        im = bpy.data.images.load(os.path.join(TEX, s, "diff.jpg")); w, h = im.size
        a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::8, ::8, :3]; bpy.data.images.remove(im)
        lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
        dims = info.get("dimensions") or [1000, 1000]
        meta[s] = {"size_m": round(float(dims[0]) / 1000.0, 3), "avg": [round(float(x), 4) for x in lin.reshape(-1, 3).mean(axis=0)]}
    json.dump(meta, open(os.path.join(TEX, "textures.json"), "w"), indent=1)
result = {"pending": pending, "pending_models": pending_models,
          "errors": [s for s in SETS if os.path.exists(os.path.join(TEX, s, "error.txt"))] + [m for m in MODELS if os.path.exists(os.path.join(MDIR, m, "error.txt"))]}
