"""Runs inside the Unreal Editor (Python plugin). Imports the Blender export and builds one walkable level:
the house at the origin, the market 60 m to the side. Re-runnable: it re-imports and rebuilds the level.
    UnrealEditor.exe <project>.uproject -ExecutePythonScript="<this file>"
Blender metres (x, y, z) become Unreal centimetres (100x, -100y, 100z)."""
import unreal, json, os, traceback, time

ROOT = r"C:\Users\jelme\Documents\CountToAThousand"
EXP = os.path.join(ROOT, "export")
LOG = os.path.join(ROOT, "Unreal", "build_level.log")
DEST = "/Game/CTT/Assets"
MAP = "/Game/CTT/Maps/L_World"
_t0 = time.time()

def log(*a):
    with open(LOG, "a", encoding="utf-8") as f: f.write("[%6.1f] " % (time.time() - _t0) + " ".join(str(x) for x in a) + "\n")
def ue(p): return unreal.Vector(p[0] * 100.0, -p[1] * 100.0, p[2] * 100.0)

def import_fbx(path, combine):
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True); ui.set_editor_property("import_as_skeletal", False)
    ui.set_editor_property("import_materials", True); ui.set_editor_property("import_textures", False); ui.set_editor_property("import_animations", False)
    ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
    sm = ui.static_mesh_import_data
    sm.set_editor_property("combine_meshes", combine); sm.set_editor_property("auto_generate_collision", False)
    sm.set_editor_property("generate_lightmap_u_vs", False); sm.set_editor_property("remove_degenerates", True)
    sm.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    for prop in ("build_nanite",):
        try: sm.set_editor_property(prop, False)
        except Exception: pass
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", path); t.set_editor_property("destination_path", DEST)
    t.set_editor_property("automated", True); t.set_editor_property("replace_existing", True); t.set_editor_property("save", False)
    t.set_editor_property("options", ui)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    out = [unreal.load_asset(p) for p in t.get_editor_property("imported_object_paths")]
    return [o for o in out if isinstance(o, unreal.StaticMesh)]

def fix_material(m, v):
    mel = unreal.MaterialEditingLibrary
    mel.delete_all_material_expressions(m)
    c = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -400, 0)
    c.set_editor_property("constant", unreal.LinearColor(v["color"][0], v["color"][1], v["color"][2], 1))
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    def const(val, prop, y):
        n = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -400, y); n.set_editor_property("r", val)
        mel.connect_material_property(n, "", prop)
    const(v["rough"], unreal.MaterialProperty.MP_ROUGHNESS, 200); const(v["metal"], unreal.MaterialProperty.MP_METALLIC, 300)
    if v["emit"] > 0:
        e = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -400, 400); k = v["emit"] * 6.0
        e.set_editor_property("constant", unreal.LinearColor(v["color"][0] * k, v["color"][1] * k, v["color"][2] * k, 1))
        mel.connect_material_property(e, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    if v["alpha"] < 1:
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
        const(v["alpha"], unreal.MaterialProperty.MP_OPACITY, 500)
    mel.recompile_material(m)

def main():
    open(LOG, "w").close(); log("start", unreal.SystemLibrary.get_engine_version())
    man = json.load(open(os.path.join(EXP, "manifest.json")))
    eal, eas = unreal.EditorAssetLibrary, unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)

    FAST = bool(os.environ.get("CTT_FAST"))   # reuse what is already imported, only rebuild the level
    def get(name, path):
        if FAST and eal.does_asset_exist(DEST + "/" + name): return [unreal.load_asset(DEST + "/" + name)]
        return import_fbx(path, True)
    meshes = {}
    for g in ("House_Ground", "House_Upper", "House_Ceilings", "Props_Ground", "Props_Upper", "Market"):
        r = get(g, os.path.join(EXP, g + ".fbx")); log("mesh", g, [x.get_name() for x in r])
        if r: meshes[g] = r[0]
    for d in man["doors"]:
        r = get("SM_" + d["name"], os.path.join(EXP, "SM_" + d["name"] + ".fbx")); log("mesh", d["name"], len(r))
        if r: meshes[d["name"]] = r[0]
    for sm in meshes.values():   # walk on the real geometry
        bs = sm.get_editor_property("body_setup")
        if bs: bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)

    fixed = 0
    for path in ([] if FAST else eal.list_assets(DEST, recursive=True)):
        a = unreal.load_asset(path)
        if isinstance(a, unreal.Material) and a.get_name() in man["materials"]:
            try: fix_material(a, man["materials"][a.get_name()]); fixed += 1
            except Exception: log("material failed", a.get_name(), traceback.format_exc())
    log("materials", fixed)

    # first-person character from the template: narrow enough for the doors, calm walking pace, no jumping about
    try:
        bp = unreal.load_asset("/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter")
        cdo = unreal.get_default_object(bp.generated_class())
        cdo.capsule_component.set_editor_property("capsule_radius", 26.0); cdo.capsule_component.set_editor_property("capsule_half_height", 84.0)
        cdo.character_movement.set_editor_property("max_walk_speed", 230.0)
        eal.save_loaded_asset(bp); log("character ok")
    except Exception: log("character failed", traceback.format_exc())

    if eal.does_asset_exist(MAP): les.load_level(MAP); [eas.destroy_actor(a) for a in eas.get_all_level_actors()]
    else: les.new_level(MAP)
    def spawn_mesh(key, loc=unreal.Vector(0, 0, 0), yaw=0.0, collide=True):
        a = eas.spawn_actor_from_object(meshes[key], loc, unreal.Rotator(0, 0, yaw)); a.set_actor_label(key)
        if not collide: a.set_actor_enable_collision(False)
        return a
    for g in ("House_Ground", "House_Upper", "House_Ceilings", "Props_Ground", "Props_Upper", "Market"):
        if g in meshes: spawn_mesh(g).set_folder_path("World")
    for d in man["doors"]:
        if d["name"] in meshes: spawn_mesh(d["name"], ue(d["loc"]), -80.0 if d["loc"][1] > -4 else 80.0).set_folder_path("Doors")   # standing open, into the room

    def comp(actor, cls): return actor.get_component_by_class(cls)
    sun = eas.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 3000), unreal.Rotator(0, -38, 115)); sun.set_actor_label("Sun")
    c = comp(sun, unreal.DirectionalLightComponent); c.set_editor_property("intensity", 20.0)   # soft, overcast-ish day so inside and outside sit in one exposure range; c.set_editor_property("light_color", unreal.Color(255, 240, 222, 255))
    c.set_editor_property("atmosphere_sun_light", True); c.set_mobility(unreal.ComponentMobility.MOVABLE)
    sky = eas.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 3000)); sky.set_actor_label("SkyLight")
    c = comp(sky, unreal.SkyLightComponent); c.set_editor_property("real_time_capture", True); c.set_editor_property("intensity", 2.5); c.set_mobility(unreal.ComponentMobility.MOVABLE)
    eas.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0)).set_actor_label("SkyAtmosphere")
    fog = eas.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0)); fog.set_actor_label("Fog")
    comp(fog, unreal.ExponentialHeightFogComponent).set_editor_property("fog_density", 0.012)
    try: eas.spawn_actor_from_class(unreal.VolumetricCloud, unreal.Vector(0, 0, 0)).set_actor_label("Clouds")
    except Exception: pass
    lights = [(l["name"], ue(l["loc"]), 22.0) for l in man["lamps"] if l["kind"] != "street"]   # daytime: street lamps stay off
    # rooms that have no lamp model yet get a plain ceiling light (game x, z in metres)
    for name, x, z, up in (("Hall", 1.5, 4.0, 0), ("Living", 6.5, 2.0, 0), ("Bath", 3.25, 1.5, 1), ("Layla", 7.5, 1.5, 1), ("Study", 3.1, 6.5, 1), ("Master", 7.5, 6.5, 1)):
        lights.append(("Ceiling_" + name, unreal.Vector(x * 100, z * 100, (280 if up else 0) + 225), 12.0))
    for name, loc, cd in lights:
        a = eas.spawn_actor_from_class(unreal.PointLight, loc); a.set_actor_label("Light_" + name); a.set_folder_path("Lights")
        c = comp(a, unreal.PointLightComponent); c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS); c.set_editor_property("intensity", cd)
        c.set_editor_property("light_color", unreal.Color(255, 214, 170, 255)); c.set_editor_property("attenuation_radius", 700.0)
        c.set_editor_property("source_radius", 6.0)
    pp = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0)); pp.set_actor_label("PostProcess")
    pp.set_editor_property("unbound", True); s = pp.get_editor_property("settings")
    for k, v in (("override_auto_exposure_min_brightness", True), ("auto_exposure_min_brightness", 1.0), ("override_auto_exposure_max_brightness", True), ("auto_exposure_max_brightness", 6.0),
                 ("override_white_temp", True), ("white_temp", 7600.0), ("override_vignette_intensity", True), ("vignette_intensity", 0.5), ("override_bloom_intensity", True), ("bloom_intensity", 0.4)):
        try: s.set_editor_property(k, v)
        except Exception: log("pp skip", k)
    pp.set_editor_property("settings", s)
    ps = eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(150, 160, 100), unreal.Rotator(0, 0, 90)); ps.set_actor_label("PlayerStart_Hall")

    try:
        gm = unreal.load_asset("/Game/FirstPerson/Blueprints/BP_FirstPersonGameMode")
        ws = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_world_settings()
        ws.set_editor_property("default_game_mode", gm.generated_class()); log("gamemode ok")
    except Exception: log("gamemode failed", traceback.format_exc())

    les.save_current_level(); eal.save_directory("/Game/CTT", only_if_is_dirty=True, recursive=True)
    log("saved", len(eas.get_all_level_actors()), "actors")
    unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(unreal.Vector(250, 520, 165), unreal.Rotator(0, -5, 60))
    try: shots(eas)
    except Exception: log("shots failed", traceback.format_exc())
    log("DONE")

def shots(eas):
    """Reference captures of the level (written to Unreal/shots) so the result can be checked without the editor."""
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    out = os.path.join(ROOT, "Unreal", "shots"); os.makedirs(out, exist_ok=True)
    rt = unreal.RenderingLibrary.create_render_target2d(world, 1280, 720, unreal.TextureRenderTargetFormat.RTF_RGBA8)
    # a one-off capture uses a fixed exposure (it cannot adapt like the game camera), so these are for checking layout and materials
    views = {"hall": ((150, 60, 160), (150, 700, 120)), "living": ((340, 350, 160), (900, 80, 80)), "kitchen": ((340, 440, 160), (800, 700, 80)),
             "landing": ((880, 400, 440), (200, 400, 400)), "layla": ((530, 270, 440), (950, 60, 330)), "master": ((640, 530, 440), (950, 760, 330)),
             "bath": ((480, 270, 440), (200, 60, 330)), "stairs": ((60, 760, 160), (60, 380, 300)),
             "market": ((9100, 3300, 165), (7400, 1000, 380)), "fruit": ((8350, 1950, 160), (8000, 1400, 120)), "above": ((500, -900, 1500), (500, 400, 100))}
    for name, (loc, tgt) in views.items():
        loc, tgt = unreal.Vector(*loc), unreal.Vector(*tgt)
        cap = eas.spawn_actor_from_class(unreal.SceneCapture2D, loc, unreal.MathLibrary.find_look_at_rotation(loc, tgt))
        c = cap.capture_component2d
        c.set_editor_property("texture_target", rt); c.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
        c.set_editor_property("capture_every_frame", False); c.set_editor_property("fov_angle", 85.0)
        for _ in range(16): c.capture_scene()
        unreal.RenderingLibrary.export_render_target(world, rt, out, name + ".png")
        eas.destroy_actor(cap); log("shot", name)

try: main()
except Exception: log("FAILED", traceback.format_exc())
