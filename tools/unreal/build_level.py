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

# Real surfaces: CC0 texture sets from Poly Haven (downloaded by tools/blender/fetch_textures.py). "tex" uses the
# texture's own colour, "tint" keeps the colour from Blender and takes only the texture's variation, bumps and sheen.
TEXDIR = os.path.join(EXP, "textures"); TEXDEST = "/Game/CTT/Textures"
# material: (texture set, mode, bump strength, how much of the texture's light/dark variation to keep)
SURFACES = {
    "M_Floor_Oak": ("laminate_floor_02", "tex", 1.0, 1.0), "M_Stair_Oak": ("oak_veneer_01", "tex", 1.0, 1.0), "M_Wood_Oak": ("oak_veneer_01", "tex", 1.0, 1.0),
    "M_Wood_Dark": ("oak_veneer_01", "tint", 1.0, 1.0), "M_Bench_Wood": ("oak_veneer_01", "tint", 1.0, 1.0), "M_Crate_Wood": ("oak_veneer_01", "tint", 1.0, 1.0), "M_Stall_Table": ("oak_veneer_01", "tint", 1.0, 1.0),
    # painted interior walls: a hint of plaster, not bare concrete
    "M_Wall_Plaster": ("painted_plaster_wall", "tint", 0.2, 0.25), "M_Wall_Kitchen": ("painted_plaster_wall", "tint", 0.2, 0.25), "M_Wall_ChildRoom": ("painted_plaster_wall", "tint", 0.2, 0.25),
    "M_Ceiling": ("painted_plaster_wall", "tint", 0.15, 0.15), "M_Floor_Tile": ("granite_tile", "tint", 1.0, 0.8),
    "M_Floor_Carpet": ("poly_wool_herringbone", "tint", 1.0, 0.7), "M_Fabric_Sofa": ("poly_wool_herringbone", "tint", 1.0, 0.8), "M_Fabric_Armchair": ("poly_wool_herringbone", "tint", 1.0, 0.8), "M_Rug": ("poly_wool_herringbone", "tint", 1.0, 0.8),
    "M_Brick_Exterior": ("red_brick_03", "tex", 1.0, 1.0), "M_Paving_Stone": ("brick_pavement_02", "tex", 1.0, 1.0),
}
_tex = {}
def texture(set_id, kind):
    """Imports export/textures/<set>/<kind>.jpg once and returns the Texture2D (kind: diff, nor, arm)."""
    key = set_id + "_" + kind
    if key in _tex: return _tex[key]
    name = "T_" + key; path = TEXDEST + "/" + name
    if not unreal.EditorAssetLibrary.does_asset_exist(path):
        src = os.path.join(TEXDIR, set_id, kind + ".jpg")
        if not os.path.exists(src): _tex[key] = None; return None
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", src); t.set_editor_property("destination_path", TEXDEST); t.set_editor_property("destination_name", name)
        t.set_editor_property("automated", True); t.set_editor_property("replace_existing", True); t.set_editor_property("save", False)
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    tex = unreal.load_asset(path)
    if tex and kind != "diff":
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP if kind == "nor" else unreal.TextureCompressionSettings.TC_MASKS)
        unreal.EditorAssetLibrary.save_loaded_asset(tex)
    _tex[key] = tex; return tex

def surface_material(m, v, set_id, mode, bump, keep, meta):
    """Textured PBR material. The meshes carry UVs in metres, so tiling is 1 / the texture's real size."""
    mel = unreal.MaterialEditingLibrary
    diff, nor, arm = texture(set_id, "diff"), texture(set_id, "nor"), texture(set_id, "arm")
    if not (diff and nor and arm): return False
    mel.delete_all_material_expressions(m)
    size = max(0.2, float(meta.get("size_m", 1.0)))
    uv = mel.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -900, 0)
    uv.set_editor_property("u_tiling", 1.0 / size); uv.set_editor_property("v_tiling", 1.0 / size)
    def sample(tex, y, kind):
        n = mel.create_material_expression(m, unreal.MaterialExpressionTextureSample, -650, y)
        n.set_editor_property("texture", tex); n.set_editor_property("sampler_type", kind)
        mel.connect_material_expressions(uv, "", n, "UVs"); return n
    d = sample(diff, 0, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    n = sample(nor, 300, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    a = sample(arm, 600, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    if mode == "tint":
        avg = meta.get("avg", [0.5, 0.5, 0.5]); lum = max(0.02, 0.2126 * avg[0] + 0.7152 * avg[1] + 0.0722 * avg[2])
        des = mel.create_material_expression(m, unreal.MaterialExpressionDesaturation, -400, 0)
        one = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -550, 150); one.set_editor_property("r", 1.0)
        mel.connect_material_expressions(d, "RGB", des, ""); mel.connect_material_expressions(one, "", des, "Fraction")
        c = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -400, 150)
        c.set_editor_property("constant", unreal.LinearColor(v["color"][0] / lum, v["color"][1] / lum, v["color"][2] / lum, 1))
        mul = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -200, 0)
        mel.connect_material_expressions(des, "", mul, "A"); mel.connect_material_expressions(c, "", mul, "B")
        flat = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -200, 150)
        flat.set_editor_property("constant", unreal.LinearColor(v["color"][0], v["color"][1], v["color"][2], 1))
        mix = mel.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, 0, 0); mix.set_editor_property("const_alpha", float(keep))
        mel.connect_material_expressions(flat, "", mix, "A"); mel.connect_material_expressions(mul, "", mix, "B")
        mel.connect_material_property(mix, "", unreal.MaterialProperty.MP_BASE_COLOR)
    else:
        mel.connect_material_property(d, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    if bump < 0.999:
        up = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -400, 350); up.set_editor_property("constant", unreal.LinearColor(0, 0, 1, 1))
        nl = mel.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, -200, 300); nl.set_editor_property("const_alpha", float(bump))
        mel.connect_material_expressions(up, "", nl, "A"); mel.connect_material_expressions(n, "RGB", nl, "B")
        mel.connect_material_property(nl, "", unreal.MaterialProperty.MP_NORMAL)
    else:
        mel.connect_material_property(n, "RGB", unreal.MaterialProperty.MP_NORMAL)
    mel.connect_material_property(a, "G", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(a, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    mel.recompile_material(m); return True

def scan_material(m, v):
    """Material of a scanned model: its own colour, normal and AO/roughness/metal maps on the mesh's own UVs."""
    mel = unreal.MaterialEditingLibrary; maps = v["maps"]
    def tex(kind):
        src = maps.get(kind)
        if not src or not os.path.exists(src): return None
        name = "T_" + os.path.splitext(os.path.basename(src))[0]; path = TEXDEST + "/" + name
        if not unreal.EditorAssetLibrary.does_asset_exist(path):
            t = unreal.AssetImportTask()
            t.set_editor_property("filename", src); t.set_editor_property("destination_path", TEXDEST); t.set_editor_property("destination_name", name)
            t.set_editor_property("automated", True); t.set_editor_property("replace_existing", True); t.set_editor_property("save", False)
            unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
        a = unreal.load_asset(path)
        if a and kind != "diff":
            a.set_editor_property("srgb", False)
            a.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP if kind == "nor" else unreal.TextureCompressionSettings.TC_MASKS)
            if kind == "nor" and "_gl_" in os.path.basename(src).lower(): a.set_editor_property("flip_green_channel", True)
            unreal.EditorAssetLibrary.save_loaded_asset(a)
        return a
    diff = tex("diff")
    if not diff: return False
    mel.delete_all_material_expressions(m)
    def sample(t, y, kind):
        n = mel.create_material_expression(m, unreal.MaterialExpressionTextureSample, -500, y)
        n.set_editor_property("texture", t); n.set_editor_property("sampler_type", kind); return n
    mel.connect_material_property(sample(diff, 0, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR), "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    nor, arm, rough, metal = tex("nor"), tex("arm"), tex("rough"), tex("metal")
    if nor: mel.connect_material_property(sample(nor, 300, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL), "RGB", unreal.MaterialProperty.MP_NORMAL)
    if arm:
        a = sample(arm, 600, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
        mel.connect_material_property(a, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION); mel.connect_material_property(a, "G", unreal.MaterialProperty.MP_ROUGHNESS)
        mel.connect_material_property(a, "B", unreal.MaterialProperty.MP_METALLIC)
    else:
        if rough: mel.connect_material_property(sample(rough, 600, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS), "R", unreal.MaterialProperty.MP_ROUGHNESS)
        if metal: mel.connect_material_property(sample(metal, 900, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS), "R", unreal.MaterialProperty.MP_METALLIC)
    if v.get("alpha", 1) < 1 or "plant" in m.get_name().lower():
        m.set_editor_property("two_sided", True)
    mel.recompile_material(m); return True

def attach_scan_materials(meshes, man):
    """The FBX import leaves slots of scanned models on the default grid material (it will not make materials whose
    textures it was told not to import), so make those materials here and put them on the slots by name."""
    eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); made = 0; seen = set()
    for sm in meshes.values():
        mats = list(sm.get_editor_property("static_materials")); changed = False
        for i, s in enumerate(mats):
            nm = str(s.get_editor_property("imported_material_slot_name"))
            if nm in ("None", ""): nm = str(s.get_editor_property("material_slot_name"))
            v = man["materials"].get(nm)
            if not v or not v.get("maps"): continue
            path = DEST + "/" + nm
            m = unreal.load_asset(path) if eal.does_asset_exist(path) else at.create_asset(nm, DEST, unreal.Material, unreal.MaterialFactoryNew())
            if nm not in seen:
                seen.add(nm)
                try:
                    if scan_material(m, v): eal.save_loaded_asset(m); made += 1
                except Exception: log("scan material failed", nm, traceback.format_exc())
            s.set_editor_property("material_interface", m); mats[i] = s; changed = True
        if changed: sm.set_editor_property("static_materials", mats); eal.save_loaded_asset(sm)
    log("scan materials", made)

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

    try: attach_scan_materials(meshes, man)
    except Exception: log("attach failed", traceback.format_exc())
    fixed = textured = scanned = 0
    try: texmeta = json.load(open(os.path.join(TEXDIR, "textures.json")))
    except Exception: texmeta = {}; log("no textures.json, plain colours only")
    for path in ([] if FAST else eal.list_assets(DEST, recursive=True)):
        a = unreal.load_asset(path)
        if isinstance(a, unreal.Material) and a.get_name() in man["materials"]:
            nm = a.get_name(); v = man["materials"][nm]
            try:
                done = False
                if v.get("maps"): done = scan_material(a, v); scanned += 1 if done else 0
                elif nm in SURFACES and SURFACES[nm][0] in texmeta:
                    done = surface_material(a, v, *SURFACES[nm], texmeta[SURFACES[nm][0]]); textured += 1 if done else 0
                if not done: fix_material(a, v)
                fixed += 1
            except Exception: log("material failed", nm, traceback.format_exc())
    log("materials", fixed, "textured", textured, "scanned", scanned)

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
    c = comp(sun, unreal.DirectionalLightComponent); c.set_editor_property("intensity", 35.0); c.set_editor_property("light_color", unreal.Color(255, 226, 190, 255))   # soft, overcast-ish day so inside and outside sit in one exposure range; c.set_editor_property("light_color", unreal.Color(255, 240, 222, 255))
    c.set_editor_property("atmosphere_sun_light", True); c.set_mobility(unreal.ComponentMobility.MOVABLE)
    sky = eas.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 3000)); sky.set_actor_label("SkyLight")
    c = comp(sky, unreal.SkyLightComponent); c.set_editor_property("real_time_capture", True); c.set_editor_property("intensity", 2.0); c.set_editor_property("light_color", unreal.Color(255, 226, 200, 255))   # takes the blue out of the sky fill indoors; c.set_mobility(unreal.ComponentMobility.MOVABLE)
    eas.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0)).set_actor_label("SkyAtmosphere")
    fog = eas.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0)); fog.set_actor_label("Fog")
    comp(fog, unreal.ExponentialHeightFogComponent).set_editor_property("fog_density", 0.012)
    try: eas.spawn_actor_from_class(unreal.VolumetricCloud, unreal.Vector(0, 0, 0)).set_actor_label("Clouds")
    except Exception: pass
    lights = [(l["name"], ue(l["loc"]), 34.0) for l in man["lamps"] if l["kind"] != "street"]   # daytime: street lamps stay off
    # rooms that have no lamp model yet get a plain ceiling light (game x, z in metres)
    for name, x, z, up in (("Hall", 1.5, 4.0, 0), ("Living", 6.5, 2.0, 0), ("Bath", 3.25, 1.5, 1), ("Layla", 7.5, 1.5, 1), ("Study", 3.1, 6.5, 1), ("Master", 7.5, 6.5, 1)):
        lights.append(("Ceiling_" + name, unreal.Vector(x * 100, z * 100, (280 if up else 0) + 225), 12.0))
    for name, loc, cd in lights:
        a = eas.spawn_actor_from_class(unreal.PointLight, loc); a.set_actor_label("Light_" + name); a.set_folder_path("Lights")
        c = comp(a, unreal.PointLightComponent); c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS); c.set_editor_property("intensity", cd)
        c.set_editor_property("light_color", unreal.Color(255, 198, 140, 255)); c.set_editor_property("attenuation_radius", 700.0)
        c.set_editor_property("source_radius", 6.0)
    pp = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0)); pp.set_actor_label("PostProcess")
    pp.set_editor_property("unbound", True); s = pp.get_editor_property("settings")
    for k, v in (("override_auto_exposure_min_brightness", True), ("auto_exposure_min_brightness", 1.0), ("override_auto_exposure_max_brightness", True), ("auto_exposure_max_brightness", 6.0),
                 ("override_white_temp", True), ("white_temp", 7000.0), ("override_color_gain", True), ("color_gain", unreal.Vector4(1.16, 1.0, 0.80, 1.0)), ("override_film_grain_intensity", True), ("film_grain_intensity", 0.2),
                 ("override_ambient_occlusion_intensity", True), ("ambient_occlusion_intensity", 0.7), ("override_vignette_intensity", True), ("vignette_intensity", 0.5), ("override_bloom_intensity", True), ("bloom_intensity", 0.4)):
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
