import bpy
import math
from mathutils import Vector


# --- projection constants (see tools/blender_buildings.py header) --------
PX_PER_UNIT = 32.0 / (math.cos(math.radians(45)))      # 45.2548
PX_PER_Z = PX_PER_UNIT * math.sin(math.radians(60))    # 39.1918
SS = 2                                                  # supersampling factor
MARGIN = 10                                             # px of padding, pre-SS


# Screen pixels per unit of the game's own height scale. The catalogue stores
# heights in canvas pixels, so a building of `height` px becomes this tall.
Z_PER_PX = 1.0 / PX_PER_Z

# ---------------------------------------------------------------------------
# geometry helpers -- meshes are built from vertex/face lists directly, which
# is far quicker in a background render than going through bpy.ops
# ---------------------------------------------------------------------------
def mesh_from(name, verts, faces, material):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    me.polygons.foreach_set('use_smooth', [False] * len(me.polygons))
    obj = bpy.data.objects.new(name, me)
    obj.data.materials.append(material)
    bpy.context.collection.objects.link(obj)
    return obj


def box(name, cx, cy, z0, z1, sx, sy, material):
    hx, hy = sx / 2.0, sy / 2.0
    v = [(cx - hx, cy - hy, z0), (cx + hx, cy - hy, z0), (cx + hx, cy + hy, z0), (cx - hx, cy + hy, z0),
         (cx - hx, cy - hy, z1), (cx + hx, cy - hy, z1), (cx + hx, cy + hy, z1), (cx - hx, cy + hy, z1)]
    f = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh_from(name, v, f, material)


def gable(name, cx, cy, z0, z1, sx, sy, ridge, material):
    """Ridge roof running along the Y axis."""
    hx, hy = sx / 2.0, sy / 2.0
    v = [(cx - hx, cy - hy, z0), (cx + hx, cy - hy, z0), (cx + hx, cy + hy, z0), (cx - hx, cy + hy, z0),
         (cx, cy - hy, z1 + ridge), (cx, cy + hy, z1 + ridge)]
    f = [(0, 1, 2, 3), (0, 1, 4), (2, 3, 5), (0, 4, 5, 3), (1, 2, 5, 4)]
    return mesh_from(name, v, f, material)


def pyramid(name, cx, cy, z0, z1, sx, sy, material):
    hx, hy = sx / 2.0, sy / 2.0
    v = [(cx - hx, cy - hy, z0), (cx + hx, cy - hy, z0), (cx + hx, cy + hy, z0), (cx - hx, cy + hy, z0),
         (cx, cy, z1)]
    f = [(0, 1, 2, 3), (0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]
    return mesh_from(name, v, f, material)


def cyl(name, cx, cy, z0, z1, r, material, seg=16, r_top=None):
    rt = r if r_top is None else r_top
    v, f = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        v.append((cx + math.cos(a) * r, cy + math.sin(a) * r, z0))
    for i in range(seg):
        a = 2 * math.pi * i / seg
        v.append((cx + math.cos(a) * rt, cy + math.sin(a) * rt, z1))
    for i in range(seg):
        j = (i + 1) % seg
        f.append((i, j, seg + j, seg + i))
    f.append(tuple(range(seg)))
    f.append(tuple(range(2 * seg - 1, seg - 1, -1)))
    return mesh_from(name, v, f, material)


def cone(name, cx, cy, z0, z1, r, material, seg=16):
    return cyl(name, cx, cy, z0, z1, r, material, seg, r_top=0.001)


def dome(name, cx, cy, z0, r, material, seg=16, rings=5):
    v, f = [], []
    for ring in range(rings + 1):
        t = ring / float(rings)
        rr = r * math.cos(t * math.pi / 2)
        zz = z0 + r * math.sin(t * math.pi / 2)
        for i in range(seg):
            a = 2 * math.pi * i / seg
            v.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr, zz))
    for ring in range(rings):
        for i in range(seg):
            j = (i + 1) % seg
            a0 = ring * seg + i
            b0 = ring * seg + j
            a1 = (ring + 1) * seg + i
            b1 = (ring + 1) * seg + j
            f.append((a0, b0, b1, a1))
    return mesh_from(name, v, f, material)


def wedge(name, cx, cy, z0, z1, sx, sy, material):
    """A lean-to / hill shape: high on -Y, sloping to 0 on +Y."""
    hx, hy = sx / 2.0, sy / 2.0
    v = [(cx - hx, cy - hy, z0), (cx + hx, cy - hy, z0), (cx + hx, cy + hy, z0), (cx - hx, cy + hy, z0),
         (cx - hx, cy - hy, z1), (cx + hx, cy - hy, z1)]
    f = [(0, 1, 2, 3), (0, 1, 5, 4), (4, 5, 2, 3), (0, 4, 3), (1, 2, 5)]
    return mesh_from(name, v, f, material)


C45 = math.sqrt(0.5)
FWD = Vector((C45, -C45, 0.0))        # horizontal, straight toward the camera
SIDE = Vector((C45, C45, 0.0))        # horizontal, across the view
UPV = Vector((0.0, 0.0, 1.0))
OCT = math.radians(-22.5)             # yaw that turns a flat face to the camera
APO = math.cos(math.radians(22.5))    # apothem of an octagon of radius 1


def obox(name, c, ex, ey, ez, material):
    """A box from a centre and three half-extent vectors."""
    v = []
    for a in (-1, 1):
        for b in (-1, 1):
            for k in (-1, 1):
                p = c + ex * a + ey * b + ez * k
                v.append((p.x, p.y, p.z))
    f = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4),
         (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]
    return mesh_from(name, v, f, material)


def seg(name, p0, p1, hu, hv, material):
    """A beam between two points -- rails, spars, limbs."""
    d = p1 - p0
    L = d.length
    if L < 1e-6:
        return None
    dz = d / L
    ref = UPV if abs(dz.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    du = dz.cross(ref).normalized()
    dv = dz.cross(du).normalized()
    return obox(name, (p0 + p1) * 0.5, dz * (L * 0.5), du * hu, dv * hv, material)


def _oct_pts(r, z, phase=OCT):
    return [Vector((math.cos(phase + i * math.pi / 4) * r,
                    math.sin(phase + i * math.pi / 4) * r, z)) for i in range(8)]


def _yaw(deg, r, z=0.0):
    a = math.radians(deg)
    return Vector((math.cos(a) * r, math.sin(a) * r, z))


def _doorway(centre, out, across, hw, hh, jamb, dark, step=None):
    """A recessed opening with jambs and a lintel, on a flat wall face.

    Doors are what tell a player the thing is enterable, so they are cut as an
    actual recess rather than painted on: a dark box pushed into the wall, a
    timber frame standing proud of it, and a stone sill in front.
    """
    obox('doorhole', centre - out * 0.05, across * hw, out * 0.06, UPV * hh, dark)
    for sx in (-1, 1):
        obox('jamb', centre + across * (hw + 0.035) * sx + out * 0.015,
             across * 0.035, out * 0.03, UPV * (hh + 0.03), jamb)
    obox('lintel', centre + UPV * (hh + 0.025) + out * 0.015,
         across * (hw + 0.09), out * 0.035, UPV * 0.035, jamb)
    if step is not None:
        obox('sill', centre + out * 0.14 - UPV * (hh - 0.025),
             across * (hw + 0.10), out * 0.13, UPV * 0.025, step)


# The organic primitives live in blender_villager, which imports this module,
# so they are reached through a lazy delegate rather than a circular import.
def _bv():
    import blender_villager as bv
    return bv


def tube(*a, **kw):
    return _bv().tube(*a, **kw)


def ball(*a, **kw):
    return _bv().ball(*a, **kw)


def patch(*a, **kw):
    return _bv().patch(*a, **kw)


DOOR_OUT = Vector((1.0, 0.0, 0.0))            # the +X gable end, facing camera
DOOR_ACROSS = Vector((0.0, 1.0, 0.0))


