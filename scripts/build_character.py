"""
build_character.py - procedural build of the portfolio robot mascot.

Run (headless):
    blender -b -P scripts/build_character.py

Outputs:
    model/robot_mascot.blend   editable source (model + materials + rig + actions + studio)
    export/robot_mascot.glb    web asset (meshes, PBR materials, armature, 4 clips, morph targets)

Conventions
    * Units: metres. Character is ~1.0 m tall, feet on Z=0, origin between the feet.
    * Character faces -Y in Blender (= +Z in glTF / Three.js, i.e. toward the default camera).
    * Character left = +X  (bones suffixed _L).
    * Every rigid shell part is its own named object, bone-parented to the rig, so shells never
      deform. Face parts carry shape keys (eyes: Happy, mouth: Talk/Flat) for future expressions.
"""
import bpy, bmesh, math, os
from math import sin, cos, pi, radians, sqrt, atan2, hypot
from mathutils import Vector, Matrix, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BLEND = os.path.join(ROOT, "model", "robot_mascot.blend")
GLB = os.path.join(ROOT, "export", "robot_mascot.glb")

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 30
scene.frame_start, scene.frame_end = 0, 120

DETAIL = 0.62        # global tessellation factor (segments around lathes / superellipsoids)
LIFT = 0.025         # extra leg length: everything above the hips is raised by this
HS = 1.38            # hand scale

def sg(n):
    return max(10, int(round(n * DETAIL)))


# ----------------------------------------------------------------------------------------------
# Collections
# ----------------------------------------------------------------------------------------------
def new_coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or scene.collection).children.link(c)
    return c

C_MASCOT = new_coll("Mascot")
C_HEAD = new_coll("Mascot_Head", C_MASCOT)
C_FACE = new_coll("Mascot_Face", C_MASCOT)
C_BODY = new_coll("Mascot_Body", C_MASCOT)
C_ARMS = new_coll("Mascot_Arms", C_MASCOT)
C_LEGS = new_coll("Mascot_Legs", C_MASCOT)
C_RIG = new_coll("Mascot_Rig", C_MASCOT)
C_STUDIO = new_coll("Studio")


# ----------------------------------------------------------------------------------------------
# Materials (Principled BSDF only -> clean glTF PBR export)
# ----------------------------------------------------------------------------------------------
def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)

def make_mat(name, color, metallic=0.0, rough=0.5, coat=0.0, coat_rough=0.05,
             emit=None, strength=0.0, spec=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = coat_rough
    b.inputs["Specular IOR Level"].default_value = spec
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    m.diffuse_color = (*color, 1)
    m.metallic, m.roughness = metallic, rough
    return m

M = {
    "shell":     make_mat("MAT_Shell_Ivory", srgb("#EEE8DC"), rough=0.34, coat=0.55, coat_rough=0.07),
    "graphite":  make_mat("MAT_Graphite", srgb("#2B2D33"), metallic=0.3, rough=0.42),
    "metal":     make_mat("MAT_Joint_DarkMetal", srgb("#4A4D55"), metallic=1.0, rough=0.3),
    "copper":    make_mat("MAT_Copper", srgb("#D0844F"), metallic=1.0, rough=0.26),
    "glass":     make_mat("MAT_Visor_Glass", srgb("#040506"), rough=0.08, coat=1.0, coat_rough=0.02, spec=0.7),
    "cavity":    make_mat("MAT_Inner_Cavity", srgb("#0C0D10"), rough=0.75),
    "eye":       make_mat("MAT_Eye_Glow", srgb("#2A1405"), emit=(1.0, 0.38, 0.035), strength=1.6, rough=0.45),
    "iris":      make_mat("MAT_Eye_Iris", srgb("#0A0604"), emit=(1.0, 0.35, 0.03), strength=0.012, rough=0.12, coat=1.0, coat_rough=0.03),
    "highlight": make_mat("MAT_Eye_Highlight", srgb("#FFF6E4"), emit=srgb("#FFF2DA"), strength=1.5),
    "mouth":     make_mat("MAT_Mouth_Glow", srgb("#2A1405"), emit=(1.0, 0.38, 0.035), strength=1.6, rough=0.45),
    "amber":     make_mat("MAT_Indicator_Amber", srgb("#2A1405"), emit=(1.0, 0.43, 0.05), strength=1.4, rough=0.35),
    "cyan":      make_mat("MAT_Indicator_Cyan", srgb("#7FE6FF"), emit=srgb("#58D6FF"), strength=3.0),
    "sole":      make_mat("MAT_Sole_Rubber", srgb("#24262B"), rough=0.62),
}


# ----------------------------------------------------------------------------------------------
# Geometry helpers
# ----------------------------------------------------------------------------------------------
def frame(origin, z, xh=None):
    """4x4 matrix whose local Z points along `z`, X as close as possible to `xh`."""
    z = Vector(z).normalized()
    if xh is None:
        xh = Vector((1, 0, 0)) if abs(z.x) < 0.9 else Vector((0, 1, 0))
    xh = Vector(xh)
    x = (xh - z * xh.dot(z))
    if x.length < 1e-6:
        x = Vector((0, 1, 0)) - z * z.y
    x.normalize()
    y = z.cross(x)
    m = Matrix.Identity(4)
    for i in range(3):
        m[i][0], m[i][1], m[i][2], m[i][3] = x[i], y[i], z[i], origin[i]
    return m

def rot_vec(v, axis, deg):
    return Quaternion(Vector(axis).normalized(), radians(deg)) @ Vector(v)

def grid_surface(rows, closed_u=True, closed_v=False, pole_start=None, pole_end=None):
    verts, faces = [], []
    nu, nr = len(rows[0]), len(rows)
    for row in rows:
        verts.extend(Vector(p) for p in row)
    mu = nu if closed_u else nu - 1
    rr = nr if closed_v else nr - 1
    for r in range(rr):
        r2 = (r + 1) % nr
        for i in range(mu):
            i2 = (i + 1) % nu
            faces.append((r * nu + i, r * nu + i2, r2 * nu + i2, r2 * nu + i))
    if pole_start is not None:
        ps = len(verts); verts.append(Vector(pole_start))
        for i in range(mu):
            faces.append((ps, (i + 1) % nu, i))
    if pole_end is not None:
        pe = len(verts); verts.append(Vector(pole_end)); b = (nr - 1) * nu
        for i in range(mu):
            faces.append((pe, b + i, b + (i + 1) % nu))
    return verts, faces

def fillet(pts, r, steps=3, closed=False):
    """Round the corners of a 2D polyline (r may be a scalar or per-point list)."""
    P = [Vector((p[0], p[1])) for p in pts]
    n = len(P)
    out = []
    rng = range(n) if closed else range(1, n - 1)
    if not closed:
        out.append(P[0])
    for i in rng:
        A, B, C = P[i - 1], P[i], P[(i + 1) % n]
        rr = r[i] if isinstance(r, (list, tuple)) else r
        u, v = A - B, C - B
        lu, lv = u.length, v.length
        if rr <= 0 or lu < 1e-9 or lv < 1e-9:
            out.append(B); continue
        u /= lu; v /= lv
        ang = math.acos(max(-1.0, min(1.0, u.dot(v))))
        if ang > pi - 0.02:
            out.append(B); continue
        t = min(rr / math.tan(ang / 2), 0.49 * lu, 0.49 * lv)
        P1, P2 = B + u * t, B + v * t
        for k in range(steps + 1):
            s = k / steps
            out.append((1 - s) ** 2 * P1 + 2 * (1 - s) * s * B + s * s * P2)
    if not closed:
        out.append(P[-1])
    return [(p.x, p.y) for p in out]

def lathe(profile, seg=48, closed_profile=False):
    prof = list(profile)
    ps = pe = None
    if not closed_profile:
        if prof[0][0] < 1e-7:
            ps = Vector((0, 0, prof[0][1])); prof = prof[1:]
        if prof[-1][0] < 1e-7:
            pe = Vector((0, 0, prof[-1][1])); prof = prof[:-1]
    seg = sg(seg)
    rows = [[Vector((r * cos(2 * pi * i / seg), r * sin(2 * pi * i / seg), z)) for i in range(seg)]
            for (r, z) in prof]
    return grid_surface(rows, True, closed_profile, ps, pe)

def sweep(path, refn, rw, rn=None, closed=True, sides=12, capn=4):
    """Tube along `path`; cross-section ellipse rw (in-surface) x rn (along ref normal)."""
    rn = rn if rn is not None else rw
    n = len(path)
    angs = [2 * pi * k / sides for k in range(sides)]
    fr = []
    for i in range(n):
        if closed:
            t = path[(i + 1) % n] - path[i - 1]
        else:
            t = path[min(i + 1, n - 1)] - path[max(i - 1, 0)]
        t.normalize()
        N = refn[i] - t * refn[i].dot(t); N.normalize()
        fr.append((t, N, t.cross(N)))

    def ring(c, N, B, s):
        return [c + B * (cos(a) * rw * s) + N * (sin(a) * rn * s) for a in angs]

    rows = [ring(path[i], fr[i][1], fr[i][2], 1.0) for i in range(n)]
    if closed:
        return grid_surface(rows, True, True)
    t0, N0, B0 = fr[0]; t1, N1, B1 = fr[-1]
    pre = [ring(path[0] - t0 * (rw * sin(pi / 2 * k / capn)), N0, B0, cos(pi / 2 * k / capn))
           for k in range(capn - 1, 0, -1)]
    post = [ring(path[-1] + t1 * (rw * sin(pi / 2 * k / capn)), N1, B1, cos(pi / 2 * k / capn))
            for k in range(1, capn)]
    return grid_surface(pre + rows + post, True, False, path[0] - t0 * rw, path[-1] + t1 * rw)


class SE:
    """Superellipsoid with per-half radii and optional warp, in local coordinates."""
    def __init__(s, A, Bf, Bb, Ct, Cb, p, warp=None):
        s.A, s.Bf, s.Bb, s.Ct, s.Cb, s.p, s.warp = A, Bf, Bb, Ct, Cb, p, warp

    def R(s, d):
        x, y, z = d
        B = s.Bf if y < 0 else s.Bb
        C = s.Ct if z > 0 else s.Cb
        v = (abs(x) / s.A) ** s.p + (abs(y) / B) ** s.p + (abs(z) / C) ** s.p
        return v ** (-1.0 / s.p)

    def P(s, d, off=0.0):
        d = Vector(d).normalized()
        p = d * (s.R(d) + off)
        return s.warp(p) if s.warp else p

    def frame_at(s, d):
        d = Vector(d).normalized()
        a = Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((1, 0, 0))
        t1 = d.cross(a).normalized(); t2 = d.cross(t1).normalized()
        h = 1e-3
        p0, p1, p2 = s.P(d), s.P(d + t1 * h), s.P(d + t2 * h)
        n = (p1 - p0).cross(p2 - p0).normalized()
        if n.dot(p0) < 0:
            n = -n
        return p0, n

    def mesh(s, nu=64, nv=32):
        nu, nv = sg(nu), max(8, int(round(nv * DETAIL)))
        rows = []
        for j in range(1, nv):
            ph = -pi / 2 + pi * j / nv
            rows.append([s.P((cos(ph) * cos(2 * pi * i / nu), cos(ph) * sin(2 * pi * i / nu), sin(ph)))
                         for i in range(nu)])
        return grid_surface(rows, True, False, s.P((0, 0, -1)), s.P((0, 0, 1)))


OBJS = []  # (object, bone_name)

def make(name, vf, mat, coll, bone, matrix=None, ref=None, dedupe=True, smooth=True):
    verts, faces = vf
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    bm = bmesh.new(); bm.from_mesh(me)
    if dedupe:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-8)
    bm.normal_update()
    c = Vector(ref) if ref is not None else sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
    s = sum(f.normal.dot(f.calc_center_median() - c) * f.calc_area() for f in bm.faces)
    if s < 0:
        for f in bm.faces:
            f.normal_flip()
    bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons))
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    if matrix is not None:
        ob.matrix_world = matrix
    OBJS.append((ob, bone))
    return ob

def add_shape_key(ob, name, verts_local):
    if not ob.data.shape_keys:
        ob.shape_key_add(name="Basis", from_mix=False)
    sk = ob.shape_key_add(name=name, from_mix=False)
    for i, co in enumerate(verts_local):
        sk.data[i].co = co
    return sk

def ball(r, seg=32, rings=16, p=2.0):
    return SE(r, r, r, r, r, p).mesh(seg, rings)

def capsule_profile(z0, z1, r0, r1, f=0.006):
    return fillet([(0, z0), (r0, z0), (r1, z1), (0, z1)], f, 6)

def tip_profile(z0, z1, r, steps=6):
    """Cylinder from z0 to z1 finished with a true hemispherical dome (fingertips)."""
    prof = [(0, z0), (r * 0.94, z0)]
    prof += fillet([(r * 0.94, z0), (r, z0 + 0.002), (r, z1)], 0.0015, 3)[1:]
    for k in range(1, steps + 1):
        ph = (pi / 2) * k / steps
        prof.append((r * cos(ph) if k < steps else 0.0, z1 + r * sin(ph)))
    return prof

def ring_profile(r_in, r_out, z0, z1, f=0.0012):
    return fillet([(r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1)], f, 3, closed=True)


# ----------------------------------------------------------------------------------------------
# HEAD - superellipsoid shell split into front mask + rear cap, with a real visor opening
# ----------------------------------------------------------------------------------------------
HC = Vector((0, 0, 0.735 + LIFT))
head = SE(A=0.290, Bf=0.232, Bb=0.250, Ct=0.205, Cb=0.188, p=2.7)
BETA = 0.05                                   # visor axis tilts slightly down
FV = Vector((0, -cos(BETA), -sin(BETA)))
XV = Vector((1, 0, 0))
UV = Vector((0, -sin(BETA), cos(BETA)))
AX, AZT, AZB, NE = 0.98, 0.74, 0.66, 3.0      # visor angular half extents / squareness
AS, RHO, RHO_S = 1.64, 0.0055, 0.0025         # seam angle, visor lip roll radius, seam roll radius
GAP = RHO_S / 0.20 + 0.0055                   # half gap (angle) - wider than the seam roll so it stays open
NT = 120

def vdir(alpha, t):
    return (FV * cos(alpha) + (XV * cos(t) + UV * sin(t)) * sin(alpha)).normalized()

def alpha0(t):
    ct, st = abs(cos(t)), abs(sin(t))
    az = AZT if sin(t) > 0 else AZB
    ax = AX * (1 - 0.05 * max(0.0, -sin(t)))
    return ((ct / ax) ** NE + (st / az) ** NE) ** (-1 / NE)

def head_pt(alpha, t, off=0.0):
    d = vdir(alpha, t)
    return d * (head.R(d) + off)

ts = [2 * pi * i / NT for i in range(NT)]

def mask_profile(t):
    a0 = alpha0(t); R0 = head.R(vdir(a0, t)); ae = AS - GAP; Rs = head.R(vdir(ae, t))
    prof = [(a0 + 0.03, -2 * RHO)]
    for k in range(7):
        th = pi - pi * k / 6
        prof.append((a0 - (RHO / R0) * sin(th), -RHO * (1 - cos(th))))
    K = 20
    for k in range(1, K):
        prof.append((a0 + (ae - a0) * k / K, 0.0))
    for k in range(7):
        th = pi * k / 6
        prof.append((ae + (RHO_S / Rs) * sin(th), -RHO_S * (1 - cos(th))))
    prof.append((ae - 0.03, -2 * RHO_S))
    return prof

def cap_profile(t):
    ab = AS + GAP; Rb = head.R(vdir(ab, t))
    prof = [(ab + 0.03, -2 * RHO_S)]
    for k in range(7):
        th = pi - pi * k / 6
        prof.append((ab - (RHO_S / Rb) * sin(th), -RHO_S * (1 - cos(th))))
    K = 24; aend = pi - 0.04
    for k in range(1, K + 1):
        prof.append((ab + (aend - ab) * k / K, 0.0))
    return prof

def band(profile_fn):
    profs = [profile_fn(t) for t in ts]
    return [[head_pt(profs[i][j][0], ts[i], profs[i][j][1]) for i in range(NT)]
            for j in range(len(profs[0]))]

TH = Matrix.Translation(HC)
make("Head_Shell_Front", grid_surface(band(mask_profile)), M["shell"], C_HEAD, "head", TH, ref=(0, 0, 0))
make("Head_Shell_Back", grid_surface(band(cap_profile), pole_end=head_pt(pi, 0)), M["shell"], C_HEAD,
     "head", TH, ref=(0, 0, 0))
make("Head_Inner_Core", SE(0.27, 0.215, 0.232, 0.19, 0.172, 2.6).mesh(48, 24), M["cavity"], C_HEAD, "head", TH)

# Visor glass: domed, recessed inside the opening, edge tucked under the lip
def glass_factor(alpha, t):
    u = min(alpha / alpha0(t), 1.0)
    return 0.970 + 0.026 * (1 - u * u)

def glass_pt(alpha, t, off=0.0):
    d = vdir(alpha, t)
    return d * (head.R(d) * glass_factor(alpha, t) + off)

KG = 16
g_rows = [[glass_pt(alpha0(t) * k / KG, t) for t in ts] for k in range(1, KG + 1)]
g_rows.append([glass_pt(alpha0(t) + 0.03, t) for t in ts])
make("Head_Visor_Glass", grid_surface(g_rows, pole_start=glass_pt(0, 0)), M["glass"], C_HEAD, "head", TH,
     ref=(0, 0, 0))

# Copper bezel bead nestled between lip and glass
bz_path, bz_n = [], []
for t in ts:
    a0 = alpha0(t); R0 = head.R(vdir(a0, t))
    a = a0 - (RHO + 0.0036) / R0
    d = vdir(a, t)
    bz_path.append(d * (head.R(d) - RHO - 0.0012)); bz_n.append(d)
make("Head_Visor_Bezel", sweep(bz_path, bz_n, 0.0036, 0.0042, closed=True, sides=12), M["copper"], C_HEAD, "head", TH)

# --- face (eyes + mouth) - raised solids that follow the glass curvature ----------------------
KR = 1 / 0.236  # metres on the visor -> radians

def visor_pt(x, y, off):
    au, av = x * KR, y * KR
    a = hypot(au, av); t = atan2(av, au)
    return glass_pt(a, t, off)

def decal_ring(cx, cy, r_in, r_out, h, seg=72, xf=None):
    prof = fillet([(r_in, -0.0010), (r_in, h), (r_out, h), (r_out, -0.0010)], [0, h * 0.7, h * 0.7, 0], 3, closed=True)
    rows = []
    for (r, z) in prof:
        row = []
        for i in range(seg):
            a = 2 * pi * i / seg
            x, y = r * cos(a), r * sin(a)
            if xf: x, y = xf(x, y)
            row.append(visor_pt(cx + x, cy + y, z))
        rows.append(row)
    return grid_surface(rows, True, True)

def decal_disc(cx, cy, r, h, seg=64, xf=None):
    prof = fillet([(0, h), (r, h), (r, -0.0010), (0, -0.0010)], [0, h * 0.6, 0, 0], 3)
    top, bot = prof[0], prof[-1]
    rows = []
    for (rr, z) in prof[1:-1]:
        row = []
        for i in range(seg):
            a = 2 * pi * i / seg
            x, y = rr * cos(a), rr * sin(a)
            if xf: x, y = xf(x, y)
            row.append(visor_pt(cx + x, cy + y, z))
        rows.append(row)
    return grid_surface(rows, True, False, visor_pt(cx, cy, top[1]), visor_pt(cx, cy, bot[1]))

def happy_xf(x, y):
    # fold the lower half of the eye up into the upper half -> a thick crescent, the classic smiling eye
    return (x, -0.7 * y) if y < 0 else (x, y)

EYE_X, EYE_Y, EYE_R = 0.104, 0.024, 0.047
FACE = {}
for side, sfx in ((1, "L"), (-1, "R")):
    cx = side * EYE_X  # character left (+X) appears on the viewer's right
    def rel_xf(gx, gy):
        # apply happy_xf in eye space to a part whose centre is offset (gx, gy) from the eye centre
        def f(x, y):
            hx, hy = happy_xf(x + gx, y + gy)
            return hx - gx, hy - gy
        return f
    g1 = (EYE_R * 0.26, EYE_R * 0.28)
    g2 = (-EYE_R * 0.30, -EYE_R * 0.30)
    parts = [
        ("Face_Eye_%s_Ring" % sfx, lambda xf=None: decal_ring(cx, EYE_Y, EYE_R * 0.70, EYE_R, 0.0022, 80, xf), "eye"),
        ("Face_Eye_%s_Iris" % sfx, lambda xf=None: decal_disc(cx, EYE_Y, EYE_R * 0.70, 0.0011, 64, xf), "iris"),
        ("Face_Eye_%s_Glint" % sfx, lambda xf=None: decal_disc(cx + g1[0], EYE_Y + g1[1], EYE_R * 0.17, 0.0026, 32,
                                                               rel_xf(*g1) if xf else None), "highlight"),
        ("Face_Eye_%s_Glint_Small" % sfx, lambda xf=None: decal_disc(cx + g2[0], EYE_Y + g2[1], EYE_R * 0.08, 0.0026, 24), "highlight"),
    ]
    for name, gen, mk in parts:
        base = gen()
        ob = make(name, base, M[mk], C_FACE, "eye_" + sfx, TH, ref=(0, 0, 0), dedupe=False)
        if "Glint" not in name:
            add_shape_key(ob, "Happy", gen(happy_xf)[0])
        else:
            # glints collapse to a point tucked behind the glass when the eyes close into crescents
            hide = visor_pt(cx, EYE_Y + EYE_R * 0.55, -0.004)
            add_shape_key(ob, "Happy", [hide.copy() for _ in base[0]])
    FACE["eye_" + sfx] = HC + visor_pt(cx, EYE_Y, 0.0)

MOUTH_Y = -0.068
def mouth_curve(half_w, sag, n=40):
    pts, nrm = [], []
    for i in range(n):
        u = -1 + 2 * i / (n - 1)
        x = u * half_w
        y = MOUTH_Y - sag * (1 - u * u)
        pts.append(visor_pt(x, y, 0.0004))
        nrm.append(visor_pt(x, y, 0.01) - visor_pt(x, y, 0.0))
    return pts, nrm

mp, mn = mouth_curve(0.026, 0.011)
mouth = make("Face_Mouth", sweep(mp, mn, 0.0042, 0.0016, closed=False, sides=10), M["mouth"], C_FACE, "mouth", TH,
             ref=None, dedupe=False)
tp, tn = mouth_curve(0.024, 0.016)
add_shape_key(mouth, "Talk", sweep(tp, tn, 0.0085, 0.0018, closed=False, sides=10)[0])
fp, fn_ = mouth_curve(0.022, 0.002)
add_shape_key(mouth, "Flat", sweep(fp, fn_, 0.0038, 0.0016, closed=False, sides=10)[0])
FACE["mouth"] = HC + visor_pt(0, MOUTH_Y - 0.008, 0.0)

# --- ear modules ---------------------------------------------------------------------------------
for side, sfx in ((1, "L"), (-1, "R")):
    p, n = head.frame_at((side, 0.03, -0.05))
    Mx = TH @ frame(p, n, (0, 0, 1))
    make("Head_Ear_%s_Base" % sfx, lathe(fillet([(0, -0.032), (0.086, -0.032), (0.086, 0.006), (0.080, 0.011), (0, 0.011)], 0.004), 64),
         M["graphite"], C_HEAD, "head", Mx)
    make("Head_Ear_%s_Rim" % sfx, lathe(fillet([(0.062, 0.004), (0.094, 0.004), (0.099, 0.016), (0.093, 0.030), (0.074, 0.034), (0.063, 0.028)],
                                                [0.002, 0.004, 0.01, 0.008, 0.004, 0.002], 5, closed=True), 72, True),
         M["shell"], C_HEAD, "head", Mx)
    make("Head_Ear_%s_CopperRing" % sfx, lathe(ring_profile(0.051, 0.063, 0.014, 0.036, 0.003), 64, True),
         M["copper"], C_HEAD, "head", Mx)
    make("Head_Ear_%s_Core" % sfx, lathe(fillet([(0, 0.043), (0.017, 0.043), (0.020, 0.040), (0.031, 0.040), (0.034, 0.037),
                                                  (0.044, 0.037), (0.047, 0.034), (0.052, 0.032), (0.052, 0.010), (0, 0.010)], 0.0012, 3), 64),
         M["graphite"], C_HEAD, "head", Mx)
    make("Head_Ear_%s_Glow" % sfx, lathe(ring_profile(0.0115, 0.0150, 0.0425, 0.0450, 0.0008), 48, True),
         M["amber"], C_HEAD, "head", Mx)

# --- antennae (own bones for secondary motion) ---------------------------------------------------
ANT = {}
for side, sfx in ((1, "L"), (-1, "R")):
    d = Vector((side * 0.47, 0.08, 0.88))
    p, n = head.frame_at(d)
    axis = (n + Vector((0, 0, 0.9))).normalized()
    Mx = TH @ frame(p, axis, (0, -1, 0))
    bn = "antenna_" + sfx
    make("Head_Antenna_%s_Collar" % sfx, lathe(fillet([(0, -0.024), (0.019, -0.024), (0.019, 0.004), (0.014, 0.011), (0.006, 0.013), (0, 0.013)], 0.003), 40),
         M["copper"], C_HEAD, bn, Mx)
    make("Head_Antenna_%s_Stem" % sfx, lathe(capsule_profile(0.008, 0.088, 0.0056, 0.0048, 0.0018), 20),
         M["graphite"], C_HEAD, bn, Mx)
    make("Head_Antenna_%s_TipCollar" % sfx, lathe(ring_profile(0.0035, 0.0072, 0.080, 0.089, 0.0015), 24, True),
         M["shell"], C_HEAD, bn, Mx)
    tip = ball(0.0125, 24, 12)
    make("Head_Antenna_%s_Tip" % sfx, tip, M["amber"], C_HEAD, bn, Mx @ Matrix.Translation((0, 0, 0.099)))
    ANT[sfx] = (HC + p, HC + p + axis * 0.11)

# --- crown indicator + rear service port + vents -------------------------------------------------
p, n = head.frame_at((0, -0.42, 1))
Mx = TH @ frame(p, n, (1, 0, 0))
make("Head_Crown_Slot", SE(0.031, 0.0085, 0.0085, 0.0062, 0.0062, 3.2).mesh(40, 16), M["graphite"], C_HEAD, "head", Mx)
make("Head_Crown_Light", SE(0.025, 0.0042, 0.0042, 0.0042, 0.0042, 3.2).mesh(40, 16), M["cyan"], C_HEAD, "head",
     Mx @ Matrix.Translation((0, 0, 0.0035)))

p, n = head.frame_at((0, 1, 0.10))
Mx = TH @ frame(p, n, (1, 0, 0))
make("Head_Back_Port_Base", lathe(fillet([(0, -0.03), (0.052, -0.03), (0.052, 0.005), (0.047, 0.009), (0, 0.009)], 0.003), 56),
     M["graphite"], C_HEAD, "head", Mx)
make("Head_Back_Port_Ring", lathe(ring_profile(0.036, 0.046, 0.002, 0.013, 0.002), 56, True), M["copper"], C_HEAD, "head", Mx)
make("Head_Back_Port_Cap", lathe(fillet([(0, 0.017), (0.024, 0.016), (0.034, 0.010), (0.034, 0.0), (0, 0.0)], 0.003), 56),
     M["shell"], C_HEAD, "head", Mx)
for i, (dz, w) in enumerate(((-0.34, 0.034), (-0.46, 0.030), (-0.58, 0.024))):
    p, n = head.frame_at((0, 1, dz))
    make("Head_Back_Vent_%d" % (i + 1), SE(w, 0.0052, 0.0052, 0.0050, 0.0050, 3.0).mesh(36, 14), M["graphite"], C_HEAD, "head",
         TH @ frame(p - n * 0.0012, n, (1, 0, 0)))

# ----------------------------------------------------------------------------------------------
# NECK + TORSO
# ----------------------------------------------------------------------------------------------
make("Body_Neck", lathe(fillet([(0, 0.0), (0.040, 0.0), (0.040, 0.014), (0.035, 0.019), (0.035, 0.026), (0.041, 0.031),
                                (0.041, 0.044), (0.035, 0.049), (0.035, 0.056), (0.039, 0.060), (0.039, 0.10), (0, 0.10)], 0.0018, 3), 48),
     M["metal"], C_BODY, "neck", Matrix.Translation((0, 0, 0.488 + LIFT)))

CC = Vector((0, 0, 0.405 + LIFT))
def chest_warp(p):
    s = 1 + 0.10 * (p.z / 0.10)
    return Vector((p.x * s, p.y * (1 + 0.04 * p.z / 0.10), p.z))
chest = SE(0.148, 0.122, 0.116, 0.105, 0.095, 2.4, warp=chest_warp)
TC = Matrix.Translation(CC)
make("Body_Chest_Shell", chest.mesh(96, 48), M["shell"], C_BODY, "chest", TC)

top_p, _ = chest.frame_at((0, 0, 1))
make("Body_Collar", lathe(fillet([(0.038, -0.010), (0.060, -0.010), (0.064, 0.0), (0.058, 0.008), (0.038, 0.008)], 0.003, 4, closed=True), 56, True),
     M["graphite"], C_BODY, "chest", Matrix.Translation(CC + top_p + Vector((0, 0, -0.004))))

# chest power core
p, n = chest.frame_at((0, -1, -0.16))
Mx = TC @ frame(p, n, (1, 0, 0))
make("Body_Core_Base", lathe(fillet([(0, -0.016), (0.046, -0.016), (0.046, 0.003), (0, 0.003)], 0.002), 56), M["graphite"], C_BODY, "chest", Mx)
make("Body_Core_Bezel", lathe(fillet([(0.031, -0.004), (0.044, -0.004), (0.045, 0.005), (0.040, 0.0105), (0.033, 0.009)],
                                     [0.001, 0.002, 0.004, 0.003, 0.001], 4, closed=True), 64, True), M["copper"], C_BODY, "chest", Mx)
make("Body_Core_Glass", lathe(fillet([(0, 0.0072), (0.020, 0.0066), (0.032, 0.0052), (0.032, -0.004), (0, -0.004)], 0.001), 56),
     M["glass"], C_BODY, "chest", Mx)
make("Body_Core_Glow_Ring", lathe(ring_profile(0.0115, 0.0165, 0.0055, 0.0085, 0.0009), 56, True), M["cyan"], C_BODY, "chest", Mx)
make("Body_Core_Glow_Dot", lathe(fillet([(0, 0.0095), (0.0055, 0.0090), (0.0055, 0.004), (0, 0.004)], 0.001), 32),
     M["cyan"], C_BODY, "chest", Mx)

# seams + copper yoke piping
def surface_path(se, center, dirs, lift):
    pts, nrm = [], []
    for d in dirs:
        p, n = se.frame_at(d)
        pts.append(center + p + n * lift); nrm.append(n)
    return pts, nrm

for side, sfx in ((1, "L"), (-1, "R")):
    dirs = [Vector((side * cos(a), 0.18, sin(a))) for a in [(-0.95 + 1.2 * k / 30) for k in range(31)]]
    pts, nrm = surface_path(chest, CC, dirs, 0.0002)
    make("Body_Chest_Seam_%s" % sfx, sweep(pts, nrm, 0.0013, 0.0011, closed=False, sides=8), M["graphite"], C_BODY, "chest")

# back hatch (conformal raised panel) + vents
def surface_patch(se, center_dir, xh, ax, az, ne, lift, rho, nt=96, nk=14):
    F = Vector(center_dir).normalized()
    X = (Vector(xh) - F * Vector(xh).dot(F)).normalized()
    U = X.cross(F)
    def dd(a, t): return (F * cos(a) + (X * cos(t) + U * sin(t)) * sin(a)).normalized()
    def ab(t): return ((abs(cos(t)) / ax) ** ne + (abs(sin(t)) / az) ** ne) ** (-1 / ne)
    tt = [2 * pi * i / nt for i in range(nt)]
    rows = []
    for k in range(1, nk + 1):
        rows.append([se.P(dd(ab(t) * k / nk, t), lift) for t in tt])
    for k in range(1, 7):
        th = pi * k / 6
        rows.append([se.P(dd(ab(t) + (rho / 0.12) * sin(th), t), lift - rho * (1 - cos(th))) for t in tt])
    rows.append([se.P(dd(ab(t) - 0.02, t), lift - 2 * rho) for t in tt])
    return grid_surface(rows, pole_start=se.P(F, lift))

make("Body_Back_Hatch", surface_patch(chest, (0, 1, 0.12), (1, 0, 0), 0.50, 0.46, 4.0, 0.0022, 0.0028), M["shell"], C_BODY, "chest",
     TC, ref=(0, 0, 0))
for i, dz in enumerate((0.25, 0.13, 0.01)):
    p, n = chest.frame_at((0, 1, dz))
    make("Body_Back_Vent_%d" % (i + 1), SE(0.030, 0.0048, 0.0048, 0.0050, 0.0050, 3.0).mesh(36, 14), M["graphite"], C_BODY, "chest",
         TC @ frame(p + n * 0.0012, n, (1, 0, 0)))

# waist + pelvis
WZ = 0.300 + LIFT
make("Body_Waist_Joint", lathe(fillet([(0, -0.024), (0.084, -0.024), (0.089, -0.017), (0.089, -0.007), (0.085, -0.004), (0.085, 0.004),
                                       (0.089, 0.007), (0.089, 0.017), (0.084, 0.024), (0, 0.024)], 0.0016, 3), 64),
     M["metal"], C_BODY, "spine", Matrix.Translation((0, 0, WZ)))
make("Body_Waist_Copper", lathe(ring_profile(0.084, 0.0905, -0.0028, 0.0028, 0.001), 64, True), M["copper"], C_BODY, "spine",
     Matrix.Translation((0, 0, WZ)))
PC = Vector((0, 0, 0.250 + LIFT))
def pelvis_warp(p):
    if p.z >= 0:
        return Vector((p.x, p.y, p.z))
    k = -p.z / 0.060
    return Vector((p.x * (1 - 0.24 * k * k), p.y * (1 - 0.10 * k * k), p.z))
pelvis = SE(0.116, 0.096, 0.098, 0.040, 0.060, 2.5, warp=pelvis_warp)
make("Body_Pelvis_Shell", pelvis.mesh(80, 36), M["shell"], C_BODY, "pelvis", Matrix.Translation(PC))
dirs = [Vector((cos(a), sin(a), 0.42)) for a in [2 * pi * k / 96 for k in range(96)]]
pts, nrm = surface_path(pelvis, PC, dirs, 0.0002)
make("Body_Pelvis_Seam", sweep(pts, nrm, 0.0012, 0.0010, closed=True, sides=8), M["graphite"], C_BODY, "pelvis")


# ----------------------------------------------------------------------------------------------
# ARMS + HANDS
# ----------------------------------------------------------------------------------------------
BONES = {}      # name -> (head, tail, parent, roll_vector)
CURL = {}       # finger bone -> world curl axis (rest)
PALM_N = {}     # hand bone -> rest palm normal (world)
ARM_ANGLE = radians(15)

def bone_def(name, head_, tail_, parent, roll):
    BONES[name] = (Vector(head_), Vector(tail_), parent, Vector(roll))

for side, sfx in ((1, "L"), (-1, "R")):
    a = Vector((side * sin(ARM_ANGLE), -0.05, -cos(ARM_ANGLE))).normalized()
    sp, sn = chest.frame_at((side, 0, 0.42))
    S = CC + sp + sn * 0.020
    E = S + a * 0.108
    W = E + a * 0.100
    inward = Vector((-side, 0, 0))
    pn = (inward - a * inward.dot(a)).normalized()          # palm normal (faces the thigh)
    l = pn.cross(a)
    fwd = l if l.y < 0 else -l                               # lateral axis pointing forward
    PALM_N["hand_" + sfx] = pn.copy()

    # shoulder socket (chest) + shoulder ball (upper arm)
    make("Arm_%s_Shoulder_Socket" % sfx, lathe(fillet([(0, -0.02), (0.040, -0.02), (0.040, 0.004), (0.035, 0.008), (0, 0.008)], 0.003), 48),
         M["metal"], C_ARMS, "chest", Matrix.Translation(CC) @ frame(sp, sn, (0, 0, 1)))
    ua = "upper_arm_" + sfx
    make("Arm_%s_Shoulder_Ball" % sfx, ball(0.044, 48, 24, 2.15), M["shell"], C_ARMS, ua, Matrix.Translation(S))
    Md = frame(S + sn * 0.034, sn, (0, 0, 1))
    make("Arm_%s_Shoulder_Disc" % sfx, lathe(fillet([(0.020, -0.012), (0.033, -0.012), (0.034, 0.004), (0.030, 0.0085), (0.022, 0.0075)],
                                                     [0.001, 0.001, 0.003, 0.002, 0.001], 4, closed=True), 56, True), M["copper"], C_ARMS, ua, Md)
    make("Arm_%s_Shoulder_Cap" % sfx, lathe(fillet([(0, -0.012), (0.0215, -0.012), (0.0215, 0.004), (0.016, 0.0072), (0, 0.0072)], 0.002), 48),
         M["graphite"], C_ARMS, ua, Md)

    MA = frame(S, a, (0, -1, 0))
    make("Arm_%s_Upper" % sfx, lathe(fillet([(0, 0.030), (0.024, 0.030), (0.0275, 0.042), (0.028, 0.084), (0.023, 0.094), (0, 0.094)], 0.005, 5), 48),
         M["shell"], C_ARMS, ua, MA)
    fa = "forearm_" + sfx
    make("Arm_%s_Elbow" % sfx, ball(0.0235, 32, 16), M["metal"], C_ARMS, fa, Matrix.Translation(E))
    make("Arm_%s_Elbow_Ring" % sfx, lathe(ring_profile(0.0215, 0.0262, -0.0035, 0.0035, 0.0012), 40, True), M["copper"], C_ARMS, fa,
         frame(E, a, (0, -1, 0)))
    ME = frame(E, a, (0, -1, 0))
    make("Arm_%s_Forearm" % sfx, lathe(fillet([(0, 0.012), (0.021, 0.012), (0.029, 0.024), (0.0365, 0.072), (0.0385, 0.088), (0.033, 0.095), (0, 0.095)],
                                               [0, 0.006, 0.01, 0.01, 0.006, 0.004, 0], 5), 56), M["shell"], C_ARMS, fa, ME)
    make("Arm_%s_Forearm_Cuff" % sfx, lathe(ring_profile(0.0345, 0.0398, 0.074, 0.083, 0.0015), 56, True), M["copper"], C_ARMS, fa, ME)

    hd = "hand_" + sfx
    def hp(prof):          # scale a lathe profile by the hand scale
        return [(r * HS, z * HS) for (r, z) in prof]
    make("Hand_%s_Wrist" % sfx, ball(0.0175, 28, 14), M["metal"], C_ARMS, hd, Matrix.Translation(W))
    MP = frame(W + a * 0.035 * HS, a, l)          # local x = l, y = pn, z = a
    make("Hand_%s_Palm" % sfx, SE(0.026 * HS, 0.0145 * HS, 0.0145 * HS, 0.0235 * HS, 0.0235 * HS, 3.0).mesh(48, 24),
         M["shell"], C_ARMS, hd, MP)
    Mpl = frame(W + a * 0.036 * HS + pn * 0.0128 * HS, pn, a)
    make("Hand_%s_Palm_Ring" % sfx, lathe(ring_profile(0.0068 * HS, 0.0102 * HS, -0.002 * HS, 0.0028 * HS, 0.0008 * HS), 40, True),
         M["copper"], C_ARMS, hd, Mpl)
    make("Hand_%s_Palm_Light" % sfx, lathe(hp(fillet([(0, 0.0024), (0.0069, 0.0022), (0.0069, -0.002), (0, -0.002)], 0.0008)), 32),
         M["amber"], C_ARMS, hd, Mpl)
    Mbk = frame(W + a * 0.036 * HS - pn * 0.0128 * HS, -pn, a)
    make("Hand_%s_Back_Plate" % sfx, lathe(hp(fillet([(0, 0.0022), (0.0105, 0.0020), (0.0118, 0.0), (0.0118, -0.003), (0, -0.003)], 0.0012)), 40),
         M["graphite"], C_ARMS, hd, Mbk)

    bone_def("clavicle_" + sfx, CC + Vector((side * 0.03, 0, 0.04)), S, "chest", (0, -1, 0))
    bone_def(ua, S, E, "clavicle_" + sfx, (0, -1, 0))
    bone_def(fa, E, W, ua, (0, -1, 0))
    bone_def(hd, W, W + a * 0.058 * HS, fa, pn)

    knuckle = W + a * 0.057 * HS
    for fname, off, fan in (("index", 0.0168, 6), ("middle", 0.0, 0), ("little", -0.0168, -6)):
        K = knuckle + fwd * off * HS
        base_dir = rot_vec(a, pn, fan * (1 if fwd.dot(pn.cross(a)) > 0 else -1))
        k_axis = base_dir.cross(pn).normalized()          # +rotation curls toward the palm
        d1 = rot_vec(base_dir, k_axis, 12)
        J = K + d1 * 0.024 * HS
        d2 = rot_vec(d1, k_axis, 16)
        T = J + d2 * 0.022 * HS
        b1, b2 = "finger_%s_01_%s" % (fname, sfx), "finger_%s_02_%s" % (fname, sfx)
        hinge = lathe(hp(fillet([(0, -0.0085), (0.0068, -0.0085), (0.0068, 0.0085), (0, 0.0085)], 0.002, 3)), 24)
        make("Hand_%s_Finger_%s_Knuckle" % (sfx, fname.title()), hinge, M["metal"], C_ARMS, b1, frame(K, k_axis, d1))
        make("Hand_%s_Finger_%s_Segment1" % (sfx, fname.title()), lathe(hp(capsule_profile(0.003, 0.0225, 0.0078, 0.0076, 0.0045)), 24),
             M["graphite"], C_ARMS, b1, frame(K, d1, pn))
        hinge2 = lathe(hp(fillet([(0, -0.0078), (0.0060, -0.0078), (0.0060, 0.0078), (0, 0.0078)], 0.0018, 3)), 24)
        make("Hand_%s_Finger_%s_Joint" % (sfx, fname.title()), hinge2, M["metal"], C_ARMS, b2, frame(J, k_axis, d2))
        make("Hand_%s_Finger_%s_Tip" % (sfx, fname.title()), lathe(hp(tip_profile(0.003, 0.0135, 0.0078)), 24),
             M["shell"], C_ARMS, b2, frame(J, d2, pn))
        bone_def(b1, K, J, hd, pn)
        bone_def(b2, J, T, b1, pn)
        CURL[b1] = k_axis.copy(); CURL[b2] = k_axis.copy()

    # thumb
    TB = W + (a * 0.024 + fwd * 0.024 + pn * 0.007) * HS
    t_dir = (a * 0.55 + fwd * 0.70 + pn * 0.40).normalized()
    t_axis = t_dir.cross(pn).normalized()
    TJ = TB + t_dir * 0.020 * HS
    t_dir2 = rot_vec(t_dir, t_axis, 14)
    TT = TJ + t_dir2 * 0.019 * HS
    make("Hand_%s_Thumb_Base" % sfx, ball(0.0092 * HS, 24, 12), M["metal"], C_ARMS, "thumb_01_" + sfx, Matrix.Translation(TB))
    make("Hand_%s_Thumb_Segment1" % sfx, lathe(hp(capsule_profile(0.002, 0.0185, 0.0080, 0.0078, 0.0045)), 24), M["graphite"], C_ARMS,
         "thumb_01_" + sfx, frame(TB, t_dir, pn))
    make("Hand_%s_Thumb_Joint" % sfx, lathe(hp(fillet([(0, -0.0078), (0.0060, -0.0078), (0.0060, 0.0078), (0, 0.0078)], 0.0018, 3)), 24),
         M["metal"], C_ARMS, "thumb_02_" + sfx, frame(TJ, t_axis, t_dir2))
    make("Hand_%s_Thumb_Tip" % sfx, lathe(hp(tip_profile(0.003, 0.0120, 0.0080)), 24),
         M["shell"], C_ARMS, "thumb_02_" + sfx, frame(TJ, t_dir2, pn))
    bone_def("thumb_01_" + sfx, TB, TJ, hd, pn)
    bone_def("thumb_02_" + sfx, TJ, TT, "thumb_01_" + sfx, pn)
    CURL["thumb_01_" + sfx] = t_axis.copy(); CURL["thumb_02_" + sfx] = t_axis.copy()


# ----------------------------------------------------------------------------------------------
# LEGS + BOOTS
# ----------------------------------------------------------------------------------------------
for side, sfx in ((1, "L"), (-1, "R")):
    x = side * 0.071
    HP, KN, AN = Vector((x, 0, 0.222 + LIFT)), Vector((x, 0, 0.152)), Vector((x, -0.004, 0.062))
    th, sh, ft = "thigh_" + sfx, "shin_" + sfx, "foot_" + sfx
    down = (0, 0, -1)
    make("Leg_%s_Hip_Joint" % sfx, ball(0.033, 36, 18), M["metal"], C_LEGS, th, Matrix.Translation(HP))
    make("Leg_%s_Thigh" % sfx, lathe(fillet([(0, 0.008), (0.031, 0.008), (0.035, 0.022), (0.036, 0.075), (0.030, 0.085), (0, 0.085)], 0.006, 4), 48),
         M["shell"], C_LEGS, th, frame(HP, down, (0, -1, 0)))
    make("Leg_%s_Knee" % sfx, ball(0.0285, 36, 18), M["metal"], C_LEGS, sh, Matrix.Translation(KN))
    for o, nm in ((1, "Outer"), (-1, "Inner")):
        ax = Vector((side * o, 0, 0))
        make("Leg_%s_Knee_Cap_%s" % (sfx, nm), lathe(fillet([(0, -0.010), (0.0205, -0.010), (0.0205, 0.002), (0.0175, 0.0058), (0, 0.0062)],
                                                             [0, 0.001, 0.002, 0.003, 0], 4), 40),
             M["copper"], C_LEGS, sh, frame(KN + ax * 0.026, ax, (0, 0, 1)))
    make("Leg_%s_Shin" % sfx, lathe(fillet([(0, 0.012), (0.030, 0.012), (0.036, 0.024), (0.046, 0.078), (0.048, 0.100), (0, 0.100)],
                                           [0, 0.006, 0.012, 0.012, 0], 5), 56),
         M["shell"], C_LEGS, sh, frame(KN, down, (0, -1, 0)))

    BC = Vector((x, -0.018, 0.036))
    def boot_warp(p, _x=x):
        toe = max(0.0, -p.y / 0.088)
        return Vector((p.x * (1 - 0.06 * toe), p.y, max(p.z, -0.019) + 0.011 * toe ** 2.6))
    boot = SE(0.054, 0.088, 0.058, 0.044, 0.032, 2.6, warp=boot_warp)
    make("Leg_%s_Boot" % sfx, boot.mesh(80, 40), M["shell"], C_LEGS, ft, Matrix.Translation(BC))
    def sole_warp(p):
        toe = max(0.0, -p.y / 0.092)
        return Vector((p.x * (1 - 0.06 * toe), p.y, p.z + 0.011 * toe ** 2.6))
    sole = SE(0.057, 0.093, 0.061, 0.0105, 0.0105, 4.0, warp=sole_warp)
    make("Leg_%s_Sole" % sfx, sole.mesh(72, 24), M["sole"], C_LEGS, ft, Matrix.Translation((x, -0.018, 0.0105)))
    # copper stripe hugging the boot just above the sole
    hz = -0.013; pts, nrm = [], []
    for k in range(96):
        tht = 2 * pi * k / 96
        c, s_ = cos(tht), sin(tht)
        B = boot.Bf if s_ < 0 else boot.Bb
        rad = ((1 - abs(hz / boot.Cb) ** boot.p) / ((abs(c) / boot.A) ** boot.p + (abs(s_) / B) ** boot.p)) ** (1 / boot.p)
        lp = boot_warp(Vector((rad * c, rad * s_, hz)))
        pts.append(BC + lp + Vector((c, s_, 0)).normalized() * 0.0006)
        nrm.append(Vector((c / boot.A, s_ / B, 0)).normalized())
    make("Leg_%s_Boot_Stripe" % sfx, sweep(pts, nrm, 0.0032, 0.0018, closed=True, sides=10), M["copper"], C_LEGS, ft)
    top = BC + Vector((0, 0.016, 0.040))
    make("Leg_%s_Ankle_Cuff" % sfx, lathe(fillet([(0.040, -0.012), (0.0525, -0.012), (0.0545, 0.0), (0.050, 0.0075), (0.040, 0.0075)], 0.003, 4, closed=True), 56, True),
         M["graphite"], C_LEGS, ft, Matrix.Translation(top))
    make("Leg_%s_Ankle_Copper" % sfx, lathe(ring_profile(0.0465, 0.0505, 0.0075, 0.0115, 0.001), 56, True), M["copper"], C_LEGS, ft,
         Matrix.Translation(top))

    bone_def(th, HP, KN, "pelvis", (0, -1, 0))
    bone_def(sh, KN, AN, th, (0, -1, 0))
    bone_def(ft, AN, Vector((x, -0.085, 0.022)), sh, (0, 0, 1))
    _ = _x = None


# ----------------------------------------------------------------------------------------------
# RIG
# ----------------------------------------------------------------------------------------------
bone_def("root", (0, 0, 0), (0, 0, 0.08), None, (0, -1, 0))
bone_def("pelvis", (0, 0, 0.215 + LIFT), (0, 0, 0.29 + LIFT), "root", (0, -1, 0))
bone_def("spine", (0, 0, 0.29 + LIFT), (0, 0, 0.36 + LIFT), "pelvis", (0, -1, 0))
bone_def("chest", (0, 0, 0.36 + LIFT), (0, 0, 0.50 + LIFT), "spine", (0, -1, 0))
bone_def("neck", (0, 0, 0.50 + LIFT), (0, 0, 0.565 + LIFT), "chest", (0, -1, 0))
bone_def("head", (0, 0, 0.565 + LIFT), (0, 0, 0.80 + LIFT), "neck", (0, -1, 0))
for sfx in ("L", "R"):
    e = FACE["eye_" + sfx]
    bone_def("eye_" + sfx, e, e + Vector((0, -0.03, 0)), "head", (0, 0, 1))
    bone_def("antenna_" + sfx, ANT[sfx][0], ANT[sfx][1], "head", (0, -1, 0))
bone_def("mouth", FACE["mouth"], FACE["mouth"] + Vector((0, -0.03, 0)), "head", (0, 0, 1))

arm_data = bpy.data.armatures.new("Rig_Mascot")
rig = bpy.data.objects.new("Rig_Mascot", arm_data)
C_RIG.objects.link(rig)
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
eb = arm_data.edit_bones
order = list(BONES.keys())
done = set()
def build_bone(n):
    if n in done:
        return
    h, t, par, roll = BONES[n]
    if par:
        build_bone(par)
    b = eb.new(n)
    b.head, b.tail = h, t
    b.align_roll(roll)
    if par:
        b.parent = eb[par]
    b.use_deform = True
    done.add(n)
for n in order:
    build_bone(n)
bpy.ops.object.mode_set(mode="OBJECT")
arm_data.display_type = "OCTAHEDRAL"
rig.show_in_front = True
bpy.context.view_layer.update()

for ob, bn in OBJS:
    b = arm_data.bones[bn]
    pw = rig.matrix_world @ b.matrix_local @ Matrix.Translation((0, b.length, 0))
    mw = ob.matrix_basis.copy()
    ob.parent = rig
    ob.parent_type = "BONE"
    ob.parent_bone = bn
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.matrix_basis = pw.inverted() @ mw
bpy.context.view_layer.update()


# ----------------------------------------------------------------------------------------------
# ANIMATION
# ----------------------------------------------------------------------------------------------
def bone_rot3(bn):
    return arm_data.bones[bn].matrix_local.to_3x3()

def q_world(bn, axis, deg):
    ax = (bone_rot3(bn).inverted() @ Vector(axis)).normalized()
    return Quaternion(ax, radians(deg))

def v_world_to_local(bn, v):
    return bone_rot3(bn).inverted() @ Vector(v)

def vert_axis(bn):
    v = bone_rot3(bn).inverted() @ Vector((0, 0, 1))
    return max(range(3), key=lambda i: abs(v[i]))

def reset_pose():
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)

def apply_pose(ops):
    reset_pose()
    for op in ops:
        kind, bn = op[0], op[1]
        pb = rig.pose.bones[bn]
        if kind == "rot":
            pb.rotation_quaternion = q_world(bn, op[2], op[3]) @ pb.rotation_quaternion
        elif kind == "rotl":
            pb.rotation_quaternion = pb.rotation_quaternion @ Quaternion(Vector(op[2]).normalized(), radians(op[3]))
        elif kind == "curl":
            pb.rotation_quaternion = q_world(bn, CURL[bn], op[2]) @ pb.rotation_quaternion
        elif kind == "loc":
            pb.location = pb.location + v_world_to_local(bn, op[2])
        elif kind == "vscale":
            sc = list(pb.scale); sc[vert_axis(bn)] = op[2]; pb.scale = sc
        elif kind == "twist_to":
            bpy.context.view_layer.update()
            Mp = pb.matrix.to_3x3()
            v_loc = bone_rot3(bn).inverted() @ PALM_N[bn]
            tgt = Vector(op[2]).normalized()
            best = max(range(-72, 73), key=lambda k: (Mp @ (Quaternion((0, 1, 0), radians(k * 2.5)) @ v_loc)).dot(tgt))
            pb.rotation_quaternion = pb.rotation_quaternion @ Quaternion((0, 1, 0), radians(best * 2.5 + op[3]))
        bpy.context.view_layer.update()

def curl_hand(sfx, f1, f2, thumb1=0.0, thumb2=0.0, fingers=("index", "middle", "little")):
    ops = []
    for fname in fingers:
        ops.append(("curl", "finger_%s_01_%s" % (fname, sfx), f1))
        ops.append(("curl", "finger_%s_02_%s" % (fname, sfx), f2))
    if thumb1 or thumb2:
        ops += [("curl", "thumb_01_" + sfx, thumb1), ("curl", "thumb_02_" + sfx, thumb2)]
    return ops

ACTIONS = []
def make_action(name, keys, frame_end, cyclic=False):
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    rig.animation_data_create()
    rig.animation_data.action = act
    prev = {}
    for f, ops in keys:
        apply_pose(ops)
        for pb in rig.pose.bones:
            q = pb.rotation_quaternion.copy()
            if pb.name in prev and q.dot(prev[pb.name]) < 0:
                q.negate(); pb.rotation_quaternion = q
            prev[pb.name] = q
            for path in ("rotation_quaternion", "location", "scale"):
                pb.keyframe_insert(path, frame=f, group=pb.name)
    act.use_frame_range = True
    act.frame_start, act.frame_end = 0, frame_end
    if cyclic:
        act.use_cyclic = True
        for fc in act.fcurves:
            fc.modifiers.new("CYCLES")
            fc.update()
    ACTIONS.append(act)
    rig.animation_data.action = None
    return act

# relaxed arm "rest" offsets shared by clips so they blend cleanly
def relaxed():
    return [("rot", "forearm_L", (1, 0, 0), -6), ("rot", "forearm_R", (1, 0, 0), -6)]

# ---- Idle: breathing bob, gentle head sway, antenna follow-through, blink -----------------------
def idle_ops(f):
    w = 2 * pi * f / 120
    b, s = sin(w), sin(w + pi / 2)
    s2 = sin(2 * w)
    ops = [("loc", "pelvis", (0, 0, 0.0028 * b)),
           ("rot", "spine", (1, 0, 0), 0.8 * b),
           ("rot", "chest", (0, 1, 0), 0.8 * s),
           ("rot", "head", (0, 1, 0), 2.6 * s), ("rot", "head", (1, 0, 0), -1.6 * b), ("rot", "head", (0, 0, 1), 2.0 * s2),
           ("rot", "antenna_L", (0, 1, 0), -5.0 * sin(w + pi / 2 - 0.9)), ("rot", "antenna_L", (1, 0, 0), 3.0 * sin(w - 0.9)),
           ("rot", "antenna_R", (0, 1, 0), -5.0 * sin(w + pi / 2 - 0.9)), ("rot", "antenna_R", (1, 0, 0), 3.0 * sin(w - 0.9)),
           ("rot", "upper_arm_L", (0, -1, 0), 1.6 * b), ("rot", "upper_arm_R", (0, 1, 0), 1.6 * b),
           ("rot", "upper_arm_L", (1, 0, 0), -1.0 * s), ("rot", "upper_arm_R", (1, 0, 0), -1.0 * s)]
    ops += relaxed()
    ops += curl_hand("L", 4 + 2 * b, 6 + 2 * b) + curl_hand("R", 4 + 2 * b, 6 + 2 * b)
    blink = {84: 1.0, 87: 0.08, 90: 1.0}
    if f in blink:
        ops += [("vscale", "eye_L", blink[f]), ("vscale", "eye_R", blink[f])]
    return ops

idle_frames = sorted(set(list(range(0, 121, 10)) + [84, 87, 90]))
make_action("Idle", [(f, idle_ops(f)) for f in idle_frames], 120, cyclic=True)

# ---- Wave: right hand raised, palm forward, three friendly waves ------------------------------
def wave_ops(osc=0.0, up=1.0, extra=()):
    ops = [("rot", "clavicle_R", (0, 1, 0), 6 * up),
           ("rot", "upper_arm_R", (0, 1, 0), 62 * up), ("rot", "upper_arm_R", (0, 0, 1), 24 * up),
           ("rot", "forearm_R", (0, 1, 0), 84 * up + osc),
           ("twist_to", "hand_R", (0, -1, 0), 0.0) if up > 0.5 else ("rot", "forearm_R", (1, 0, 0), -6),
           ("rot", "head", (0, -1, 0), 6 * up), ("rot", "head", (0, 0, -1), 5 * up), ("rot", "head", (1, 0, 0), -3 * up),
           ("rot", "chest", (0, -1, 0), 2.5 * up),
           ("rot", "upper_arm_L", (0, -1, 0), 3 * up), ("rot", "forearm_L", (1, 0, 0), -8),
           ("vscale", "eye_L", 1 - 0.12 * up), ("vscale", "eye_R", 1 - 0.12 * up),
           ("vscale", "mouth", 1 + 0.25 * up)]
    ops += curl_hand("R", -6 * up + 4 * (1 - up), -4 * up + 6 * (1 - up), -12 * up, -6 * up)
    ops += curl_hand("L", 5, 7)
    return ops + list(extra)

make_action("Wave", [
    (0, idle_ops(0)), (16, wave_ops(0, 1)), (24, wave_ops(16, 1)), (32, wave_ops(-14, 1)), (40, wave_ops(16, 1)),
    (48, wave_ops(-14, 1)), (56, wave_ops(12, 1)), (64, wave_ops(0, 1)), (82, wave_ops(0, 0.0)), (90, idle_ops(0))], 90)

# ---- Explain: both forearms forward, palms up, rhythmic beats + talking mouth -----------------
def explain_ops(beat_r=0.0, beat_l=0.0, nod=0.0, talk=1.0, amt=1.0):
    ops = [("rot", "upper_arm_R", (1, 0, 0), -34 * amt), ("rot", "upper_arm_R", (0, 1, 0), 10 * amt),
           ("rot", "upper_arm_L", (1, 0, 0), -30 * amt), ("rot", "upper_arm_L", (0, -1, 0), 12 * amt),
           ("rot", "forearm_R", (1, 0, 0), -(64 + beat_r) * amt - 6 * (1 - amt)), ("rot", "forearm_R", (0, 0, 1), 18 * amt),
           ("rot", "forearm_L", (1, 0, 0), -(58 + beat_l) * amt - 6 * (1 - amt)), ("rot", "forearm_L", (0, 0, -1), 18 * amt),
           ("twist_to", "hand_R", (0.25, -0.2, 1.0), 0.0), ("twist_to", "hand_L", (-0.25, -0.2, 1.0), 0.0),
           ("rot", "head", (1, 0, 0), nod), ("rot", "chest", (1, 0, 0), 2 * amt),
           ("vscale", "mouth", 1 + 0.45 * talk)]
    ops += curl_hand("R", -4, 2, -10, -4) + curl_hand("L", -4, 2, -10, -4)
    return ops

make_action("Explain", [
    (0, idle_ops(0)), (16, explain_ops(0, 0, 0, 0.0)), (26, explain_ops(-10, 0, 4, 1.0)), (36, explain_ops(4, -8, -1, 0.2)),
    (46, explain_ops(-8, 6, 3, 1.0)), (56, explain_ops(6, -10, -2, 0.3)), (66, explain_ops(-6, 2, 3, 1.0)),
    (78, explain_ops(0, 0, 0, 0.0)), (96, explain_ops(0, 0, 0, 0.0, 0.0)), (105, idle_ops(0))], 105)

# ---- Point: right arm extended out to the side (toward page content), head + eyes follow --------
def point_ops(amt=1.0, settle=0.0):
    ops = [("rot", "clavicle_R", (0, 1, 0), 4 * amt),
           ("rot", "upper_arm_R", (0, 1, 0), (76 + settle) * amt), ("rot", "upper_arm_R", (0, 0, 1), 34 * amt),
           ("rot", "forearm_R", (0, 1, 0), 8 * amt), ("rot", "forearm_R", (0, 0, 1), 6 * amt),
           ("twist_to", "hand_R", (0, -0.25, -1.0), 0.0) if amt > 0.5 else ("rot", "forearm_R", (1, 0, 0), -6),
           ("rot", "chest", (0, 0, -1), 7 * amt), ("rot", "head", (0, 0, -1), 22 * amt), ("rot", "head", (0, -1, 0), 4 * amt),
           ("loc", "eye_L", (-0.010 * amt, 0, 0.002 * amt)), ("loc", "eye_R", (-0.010 * amt, 0, 0.002 * amt)),
           ("rot", "forearm_L", (1, 0, 0), -8)]
    ops += [("curl", "finger_index_01_R", -6 * amt), ("curl", "finger_index_02_R", -4 * amt),
            ("curl", "finger_middle_01_R", 80 * amt), ("curl", "finger_middle_02_R", 85 * amt),
            ("curl", "finger_little_01_R", 84 * amt), ("curl", "finger_little_02_R", 88 * amt),
            ("curl", "thumb_01_R", 30 * amt), ("curl", "thumb_02_R", 35 * amt)]
    ops += curl_hand("L", 5, 7)
    return ops

make_action("Point", [
    (0, idle_ops(0)), (18, point_ops(1.0, 4)), (26, point_ops(1.0, -2)), (34, point_ops(1.0, 0)), (60, point_ops(1.0, 1)),
    (80, point_ops(0.0)), (90, idle_ops(0))], 90)

reset_pose()
# keep the clips visible as muted NLA tracks so they are easy to find and are exported
for act in ACTIONS:
    tr = rig.animation_data.nla_tracks.new()
    tr.name = act.name
    tr.strips.new(act.name, 0, act)
    tr.mute = True
rig.animation_data.action = None
bpy.context.view_layer.update()


# ----------------------------------------------------------------------------------------------
# STUDIO (for renders; not exported)
# ----------------------------------------------------------------------------------------------
def add_area(name, loc, target, power, size, color):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.size, ld.color = power, size, color
    ld.shape = "DISK"
    lo = bpy.data.objects.new(name, ld); C_STUDIO.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return lo

add_area("Light_Key", (-1.5, -2.0, 2.1), (0, 0, 0.55), 220, 1.4, (1.0, 0.95, 0.88))
add_area("Light_Fill", (2.0, -1.6, 0.9), (0, 0, 0.5), 70, 2.0, (0.86, 0.92, 1.0))
add_area("Light_Rim_L", (-1.4, 1.8, 1.6), (0, 0, 0.6), 160, 1.0, (1.0, 0.97, 0.92))
add_area("Light_Rim_R", (1.5, 1.6, 1.8), (0, 0, 0.6), 140, 1.0, (0.9, 0.95, 1.0))

cd = bpy.data.cameras.new("Camera"); cd.lens = 85
cam = bpy.data.objects.new("Camera", cd); C_STUDIO.objects.link(cam)
cam.location = (0, -3.0, 0.62)
cam.rotation_euler = (Vector((0, 0, 0.5)) - cam.location).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam

# cyclorama backdrop
prof = fillet([(-6.0, 0.0), (2.2, 0.0), (2.2, 5.0)], 1.4, 16)
rows = [[Vector((x, y, z)) for (y, z) in prof] for x in (-6, 6)]
cyc_v, cyc_f = grid_surface(rows, closed_u=False)
me = bpy.data.meshes.new("Backdrop"); me.from_pydata([tuple(v) for v in cyc_v], [], cyc_f)
me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
bd = bpy.data.objects.new("Backdrop", me); C_STUDIO.objects.link(bd)
bd.data.materials.append(make_mat("MAT_Studio_Backdrop", srgb("#4E6577"), rough=0.85))

world = bpy.data.worlds.new("World"); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes["Background"]
hdr = os.path.join(os.path.dirname(bpy.app.binary_path), "%d.%d" % bpy.app.version[:2], "datafiles", "studiolights", "world", "studio.exr")
if os.path.exists(hdr):
    env = world.node_tree.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(hdr)
    env.image.pack()          # keep the .blend self-contained (studio lighting only, not exported)
    world.node_tree.links.new(env.outputs["Color"], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 0.35


# ----------------------------------------------------------------------------------------------
# SAVE + EXPORT
# ----------------------------------------------------------------------------------------------
os.makedirs(os.path.dirname(BLEND), exist_ok=True)
os.makedirs(os.path.dirname(GLB), exist_ok=True)

tris = 0
for ob, _ in OBJS:
    me = ob.data
    me.calc_loop_triangles()
    tris += len(me.loop_triangles)
print("MASCOT_STATS objects=%d bones=%d triangles=%d actions=%s" %
      (len(OBJS), len(arm_data.bones), tris, [a.name for a in ACTIONS]))

bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)

bpy.ops.object.select_all(action="DESELECT")
for ob, _ in OBJS:
    ob.select_set(True)
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.gltf(
    filepath=GLB, export_format="GLB", use_selection=True, export_apply=True, export_yup=True,
    export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
    export_optimize_animation_size=False, export_morph=True, export_morph_normal=True,
    export_skins=True, export_lights=False, export_cameras=False, export_extras=False,
    export_reset_pose_bones=True)
print("MASCOT_EXPORT", GLB, os.path.getsize(GLB))
