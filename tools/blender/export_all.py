"""Save the .blend and export everything for Unreal: one FBX per library prop (at its own origin),
plus assembled House.fbx and Market.fbx. Unreal import: scale 1.0, 'Convert Scene' on, combine meshes off."""
import bpy, os
ROOT = r"C:\Users\jelme\Documents\CountToAThousand"
EXP = os.path.join(ROOT, "export"); os.makedirs(os.path.join(EXP, "props"), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "blender", "CountToAThousand.blend"))

def export(path, objs):
    vl = bpy.context.view_layer
    hidden = [(c, c.hide_viewport) for c in bpy.data.collections]
    for c in bpy.data.collections: c.hide_viewport = False
    bpy.ops.object.select_all(action='DESELECT')
    objs = [o for o in objs if o.type == 'MESH' and o.name in vl.objects]
    for o in objs: o.select_set(True)
    if objs:
        vl.objects.active = objs[0]
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS',
                                 axis_forward='-Y', axis_up='Z', mesh_smooth_type='FACE', use_mesh_modifiers=True, bake_space_transform=False)
    for c, h in hidden: c.hide_viewport = h
    return len(objs)

n = {}
for lib in ("Props_Library", "Market_Library"):
    for o in bpy.data.collections[lib].objects:
        export(os.path.join(EXP, "props", o.name + ".fbx"), [o])
    n[lib] = len(bpy.data.collections[lib].objects)
house = [o for o in bpy.data.collections["House"].all_objects]
n["house"] = export(os.path.join(EXP, "House.fbx"), house)
mk = [o for c in ("Market_Square", "Market_Facades") for o in bpy.data.collections[c].objects]
n["market"] = export(os.path.join(EXP, "Market.fbx"), mk)
result = n
