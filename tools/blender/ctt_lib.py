"""Shared helpers for building the Count to a Thousand asset set in Blender (Z up, metres).
Game coordinates (x, z) map to Blender (x, -z). Run with exec() inside Blender."""
import bpy, bmesh, math, os, re
from mathutils import Vector, Matrix

H = 2.6          # ceiling height
SLAB = 0.2       # floor thickness between storeys
UP = H + SLAB    # z of the upper floor

def mat(name, color, rough=0.8, metal=0.0, emit=0.0, alpha=1.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    c = color if isinstance(color, (tuple, list)) else (((color >> 16) & 255) / 255, ((color >> 8) & 255) / 255, (color & 255) / 255)
    c = tuple(pow(v, 2.2) for v in c[:3])  # sRGB hex -> linear
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = emit
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    m.diffuse_color = (*c, alpha)
    return m

def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c

def _box_uv(bm, loc):
    """UVs in metres, projected along each face's dominant axis, so a texture has the same real size on every surface."""
    uv = bm.loops.layers.uv.verify(); ox, oy, oz = loc
    for f in bm.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            x, y, z = l.vert.co.x + ox, l.vert.co.y + oy, l.vert.co.z + oz
            l[uv].uv = (x, y) if ax == 2 else ((y, z) if ax == 0 else (x, z))

def _finish(name, bm, m, col, loc=(0, 0, 0), smooth=False):
    bm.normal_update(); _box_uv(bm, loc)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); o.location = loc
    if m: me.materials.append(m)
    col.objects.link(o); return o

def box(name, size, center, m, col, bevel=0.0, origin=None):
    """Axis-aligned box. `center` is the box centre; object origin defaults to the bottom centre."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, min(size) * 0.45), segments=2, profile=0.7, affect='EDGES')
    org = Vector(origin) if origin else Vector((center[0], center[1], center[2] - size[2] / 2))
    bmesh.ops.translate(bm, vec=Vector(center) - org, verts=bm.verts)
    return _finish(name, bm, m, col, org, smooth=False)

def cyl(name, r, h, center, m, col, segs=24, r2=None, axis='Z'):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r if r2 is None else r2, depth=h)
    if axis == 'X': bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'Y'), verts=bm.verts)
    if axis == 'Y': bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'X'), verts=bm.verts)
    return _finish(name, bm, m, col, center, smooth=True)

def sphere(name, r, center, m, col, scale=(1, 1, 1), segs=20):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=segs // 2, radius=r)
    bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
    return _finish(name, bm, m, col, center, smooth=True)

def join(name, objs, col=None):
    """Join objects into one, origin at the first object's origin."""
    objs = [o for o in objs if o]
    with bpy.context.temp_override(active_object=objs[0], object=objs[0], selected_objects=objs, selected_editable_objects=objs):
        bpy.ops.object.join()
    o = objs[0]; o.name = name; o.data.name = name
    if col and o.name not in col.objects:
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o)
    return o

def g(x, z, y=0.0):
    """Game (x, z, height) -> Blender (x, y, z)."""
    return (x, -z, y)

def wall(name, axis, c, a, b, z0, m, col, openings=(), thick=0.12, height=H):
    """Wall along game axis 'x' (constant game z=c, from x=a to b) or 'z' (constant game x=c, from z=a to b).
    openings: (start, end, bottom, top) along the wall. Returns the pieces."""
    parts = []; ops = sorted(openings)
    def piece(s, e, lo, hi):
        if e - s < 1e-4 or hi - lo < 1e-4: return
        mid, ln = (s + e) / 2, e - s
        if axis == 'x': parts.append(box(name, (ln, thick, hi - lo), (mid, -c, z0 + (lo + hi) / 2), m, col))
        else: parts.append(box(name, (thick, ln, hi - lo), (c, -mid, z0 + (lo + hi) / 2), m, col))
    cur = a
    for s, e, lo, hi in ops:
        piece(cur, s, 0, height); piece(s, e, 0, lo); piece(s, e, hi, height); cur = e
    piece(cur, b, 0, height)
    return parts

def frame(name, axis, c, s, e, lo, hi, z0, m, col, depth=0.16, t=0.035, glass=None, sill=None):
    """Door or window frame in an opening; optional glass pane and inner sill board."""
    parts = []
    def bx(u0, u1, v0, v1, d=depth, mm=m, off=0.0):
        um, ul, vm, vl = (u0 + u1) / 2, u1 - u0, (v0 + v1) / 2, v1 - v0
        if axis == 'x': parts.append(box(name, (ul, d, vl), (um, -c + off, z0 + vm), mm, col))
        else: parts.append(box(name, (d, ul, vl), (c + off, -um, z0 + vm), mm, col))
    bx(s, s + t, lo, hi); bx(e - t, e, lo, hi); bx(s, e, hi - t, hi)
    if lo > 0.05: bx(s, e, lo, lo + t)
    if glass:
        bx(s + t, e - t, lo + t, hi - t, 0.012, glass)
        bx((s + e) / 2 - 0.02, (s + e) / 2 + 0.02, lo + t, hi - t, 0.05)
    return parts


# ---------------------------------------------------------------- scanned models (Poly Haven, CC0)
MODELS = r"C:\Users\jelme\Documents\CountToAThousand\export\models"

def _bounds(me):
    xs = [v.co for v in me.vertices]
    return Vector((min(c.x for c in xs), min(c.y for c in xs), min(c.z for c in xs))), Vector((max(c.x for c in xs), max(c.y for c in xs), max(c.z for c in xs)))

def scan(model_id, lib, like=None, name=None, yaw=0.0, height=None, wall=False):
    """A scanned model from export/models/<id> (see fetch_textures.py) as a library prop, front facing -Y.
    like: an existing library prop to replace; the scan is stretched onto its bounding box, so everything placed on or
    around it still fits, and it takes over its name. Otherwise it keeps its real size (or is scaled to `height`) with
    the origin at the bottom centre, or at the centre of its back when it hangs on a wall. Returns `like` if the
    model has not been downloaded, so the scene still builds without the downloads."""
    path = os.path.join(MODELS, model_id, model_id + ".gltf")
    if not os.path.exists(path): return like
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == 'MESH']
    for o in meshes:
        o.data = o.data.copy(); o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4); o.parent = None
    o = meshes[0]
    if len(meshes) > 1:
        with bpy.context.temp_override(active_object=o, object=o, selected_objects=meshes, selected_editable_objects=meshes):
            bpy.ops.object.join()
    for x in [x for x in bpy.data.objects if x not in before and x != o]:   # empties and other leftovers of the import
        bpy.data.objects.remove(x, do_unlink=True)
    me = o.data
    if yaw: me.transform(Matrix.Rotation(math.radians(yaw), 4, 'Z'))
    lo, hi = _bounds(me)
    if like is not None:
        tlo, thi = _bounds(like.data)
        sc = [(thi[i] - tlo[i]) / max(1e-6, hi[i] - lo[i]) for i in range(3)]
        me.transform(Matrix.Translation(tlo) @ Matrix.Diagonal((sc[0], sc[1], sc[2], 1)) @ Matrix.Translation(-lo))
    else:
        k = (height / (hi.z - lo.z)) if height else 1.0
        org = Vector(((lo.x + hi.x) / 2, hi.y, (lo.z + hi.z) / 2)) if wall else Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
        me.transform(Matrix.Scale(k, 4) @ Matrix.Translation(-org))
    for i, m in enumerate(me.materials):
        if not m: continue
        m.name = "M_PH_%s%s" % (model_id, "" if i == 0 else "_%d" % i)
        for nd in m.node_tree.nodes:
            if nd.type == 'TEX_IMAGE' and nd.image:
                fp = bpy.path.abspath(nd.image.filepath)
                kind = re.search(r"_(diff|nor|arm|rough|metal)(?:_gl|_dx)?_\dk\.", os.path.basename(fp).lower())   # the map type sits just before the resolution
                if kind: m["ph_" + kind.group(1)] = fp
    nm = name or (like.name if like is not None else "SM_" + model_id)
    if like is not None: bpy.data.objects.remove(like, do_unlink=True)
    for c in list(o.users_collection): c.objects.unlink(o)
    lib.objects.link(o); o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0); o.scale = (1, 1, 1); o.name = nm; me.name = nm
    for p in me.polygons: p.use_smooth = True
    return o
