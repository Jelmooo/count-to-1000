"""Shared helpers for building the Count to a Thousand asset set in Blender (Z up, metres).
Game coordinates (x, z) map to Blender (x, -z). Run with exec() inside Blender."""
import bpy, bmesh, math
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
