"""Runs inside the Unreal Editor. Imports every voice line (export/vo_wav/<lineId>.wav) as a SoundWave in /Game/CTT/VO.
Line ids are the keys used in data/script.json, so the voices can be replaced file by file later.
    UnrealEditor.exe <project>.uproject -ExecutePythonScript="<this file>" """
import unreal, os, glob, time, traceback
ROOT = r"C:\Users\jelme\Documents\CountToAThousand"
LOG = os.path.join(ROOT, "Unreal", "import_vo.log")
def log(*a):
    with open(LOG, "a", encoding="utf-8") as f: f.write(" ".join(str(x) for x in a) + "\n")
try:
    open(LOG, "w").close()
    files = sorted(glob.glob(os.path.join(ROOT, "export", "vo_wav", "*.wav")))
    tasks = []
    for p in files:
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", p); t.set_editor_property("destination_path", "/Game/CTT/VO")
        t.set_editor_property("destination_name", "VO_" + os.path.splitext(os.path.basename(p))[0])
        t.set_editor_property("automated", True); t.set_editor_property("replace_existing", True); t.set_editor_property("save", True)
        tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    n = len([a for a in unreal.EditorAssetLibrary.list_assets("/Game/CTT/VO") ])
    log("files", len(files), "assets", n, "DONE")
except Exception:
    log("FAILED", traceback.format_exc())
