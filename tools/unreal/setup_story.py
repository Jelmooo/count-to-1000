"""Runs inside the Unreal Editor after the C++ module is built. Imports the placeholder figures and makes
the level use the story game mode (ACttGameMode), which spawns the director that plays the story."""
import unreal, os, glob, traceback
ROOT = r"C:\Users\jelme\Documents\CountToAThousand"
LOG = os.path.join(ROOT, "Unreal", "setup_story.log")
def log(*a):
    with open(LOG, "a", encoding="utf-8") as f: f.write(" ".join(str(x) for x in a) + "\n")
try:
    open(LOG, "w").close()
    man = __import__("json").load(open(os.path.join(ROOT, "export", "manifest.json")))
    tasks = []
    for p in sorted(glob.glob(os.path.join(ROOT, "export", "SM_Fig_*.fbx"))):
        ui = unreal.FbxImportUI()
        ui.set_editor_property("import_mesh", True); ui.set_editor_property("import_as_skeletal", False); ui.set_editor_property("import_materials", True)
        ui.set_editor_property("import_textures", False); ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
        ui.static_mesh_import_data.set_editor_property("combine_meshes", True); ui.static_mesh_import_data.set_editor_property("auto_generate_collision", False)
        t = unreal.AssetImportTask(); t.set_editor_property("filename", p); t.set_editor_property("destination_path", "/Game/CTT/Assets")
        t.set_editor_property("automated", True); t.set_editor_property("replace_existing", True); t.set_editor_property("save", True); t.set_editor_property("options", ui)
        tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    log("figures", [str(x) for t in tasks for x in t.get_editor_property("imported_object_paths")])
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); les.load_level("/Game/CTT/Maps/L_World")
    gm = unreal.load_class(None, "/Script/CountToAThousand.CttGameMode")
    ws = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_world_settings()
    ws.set_editor_property("default_game_mode", gm); les.save_current_level()
    unreal.EditorAssetLibrary.save_directory("/Game/CTT", only_if_is_dirty=True, recursive=True)
    log("gamemode", gm, "DONE")
except Exception:
    log("FAILED", traceback.format_exc())
