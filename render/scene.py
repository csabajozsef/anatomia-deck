"""Bicepsz könyökhajlítás: BodyParts3D modellek, Blender (Cycles + Freestyle).
Futtatás: python3 scene.py <stílus: shaded|flat> <paletta: oi|ab> <kimeneti mappa> [kocka-index ...]
"""
import sys, os, json, math, struct
import numpy as np
import bpy
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

D = os.environ.get('BP3D_DIR', 'render/bodyparts3d/assets/BodyParts3D_data/stl').rstrip('/') + '/'  # a BodyParts3D STL-mappája
STYLE = sys.argv[1] if len(sys.argv) > 1 else 'shaded'
PAL = sys.argv[2] if len(sys.argv) > 2 else 'oi'
OUT = sys.argv[3] if len(sys.argv) > 3 else '/home/claude/r3d/out'
ONLY = [int(x) for x in sys.argv[4:]]
os.makedirs(OUT, exist_ok=True)

N = 17                      # képkockák száma 0..120°
ANG = [120.0 * i / (N - 1) for i in range(N)]
RES = 720

BONES_FIX = {'sca': 'FMA13395', 'hum': 'FMA23130', 'cla': 'FMA13322', 'cc': 'BP28',
             'man': 'FMA7486', 'stb': 'FMA7487', 'xip': 'FMA7488'}
RIBS = ['FMA7857', 'FMA7882', 'FMA7909', 'FMA7957', 'FMA8066', 'FMA8175', 'FMA8229', 'FMA8283', 'FMA8364', 'FMA8445']
VERT = ['FMA9165', 'FMA9187', 'FMA9209', 'FMA9248', 'FMA9922', 'FMA9945', 'FMA9968', 'FMA9991']
FORE = {'rad': 'FMA23464', 'uln': 'FMA23467'}
HAND = ['FMA23725', 'FMA24435', 'FMA24437', 'FMA24439', 'FMA24441', 'FMA24443', 'FMA24446', 'FMA24448',
        'FMA24450', 'FMA24451', 'FMA24452', 'FMA24453', 'FMA24454', 'FMA24455', 'FMA24456', 'FMA24457', 'FMA24458',
        'FMA24459', 'FMA24460', 'FMA24461', 'FMA24462', 'FMA24463', 'FMA24464', 'FMA24466', 'FMA24468', 'FMA24470', 'FMA24472']
MUS = {'bl': 'FMA37686', 'bs': 'FMA37684'}
PAL_C = {'oi': {'org': (0.0, 0.447, 0.698), 'ins': (0.902, 0.624, 0.0)},
         'ab': {'org': (0.184, 0.357, 0.827), 'ins': (0.180, 0.620, 0.310)}}[PAL]


def srgb(c):
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


def hexc(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


# ---------- jelenet ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def imp(fid, name):
    bpy.ops.wm.stl_import(filepath=D + fid + '.stl')
    o = bpy.context.selected_objects[0]
    o.name = name
    return o


def mat(name, col, rough=1.0, tex=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*srgb(col), 1)
    b.inputs['Roughness'].default_value = rough
    if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = 0.05
    if tex == 'fiber':
        tc = nt.nodes.new('ShaderNodeTexCoord'); wv = nt.nodes.new('ShaderNodeTexWave')
        wv.wave_type = 'BANDS'; wv.bands_direction = 'X'; wv.inputs['Scale'].default_value = 26
        wv.inputs['Distortion'].default_value = 1.5; wv.inputs['Detail'].default_value = 1.0
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        dark = tuple(c * 0.78 for c in col)
        mx.inputs[6].default_value = (*srgb(dark), 1); mx.inputs[7].default_value = (*srgb(col), 1)
        ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[1].position = 0.65
        nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
        nt.links.new(wv.outputs['Fac'], ramp.inputs['Fac'])
        nt.links.new(ramp.outputs['Color'], mx.inputs['Factor'])
        nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    return m


FLAT = STYLE == 'flat'
M_BONE = mat('bone', hexc('#F2F0EA') if not FLAT else hexc('#FFFFFF'))
M_RIB = mat('rib', hexc('#E9E7E1') if not FLAT else hexc('#FFFFFF'))
M_MUS = mat('mus', hexc('#C9564A') if not FLAT else hexc('#D0574B'), tex=None if FLAT else 'fiber')
M_TEN = mat('ten', hexc('#EDC2B6'))
M_ORG = mat('org', PAL_C['org'])
M_INS = mat('ins', PAL_C['ins'])

objs = {}
for k, f in BONES_FIX.items(): objs[k] = imp(f, k)
for i, f in enumerate(RIBS): objs['rib%d' % i] = imp(f, 'rib%d' % i)
for i, f in enumerate(VERT): objs['v%d' % i] = imp(f, 'v%d' % i)
for k, f in FORE.items(): objs[k] = imp(f, k)
for i, f in enumerate(HAND): objs['hand%d' % i] = imp(f, 'hand%d' % i)
for k, f in MUS.items(): objs[k] = imp(f, k)

for k, o in objs.items():
    o.data.materials.clear()
    if k.startswith('rib') or k.startswith('v') or k in ('cc', 'man', 'stb', 'xip'):
        o.data.materials.append(M_RIB)
    elif k in MUS:
        for m in (M_MUS, M_TEN): o.data.materials.append(m)
    else:
        o.data.materials.append(M_BONE)
    for p in o.data.polygons: p.use_smooth = True


def verts(o):
    a = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', a); return a.reshape(-1, 3)


# ---------- könyöktengely ----------
H = verts(objs['hum']); zmin = H[:, 2].min()
slab = H[H[:, 2] < zmin + 22]
C = slab.mean(0)
u, s_, vt = np.linalg.svd(slab[:, :2] - slab[:, :2].mean(0))
ax = np.array([vt[0, 0], vt[0, 1], 0.0]); ax /= np.linalg.norm(ax)
C = C + np.array([0, 0, 4.0])


def Rm(theta, axis):
    return np.array(Matrix.Rotation(theta, 3, Vector(axis)))


# előjel: a hajlítás az alkart előre (−y) vigye
probe = np.array([C[0], C[1], C[2] - 200])
if (Rm(math.radians(60), ax) @ (probe - C))[1] > 0: ax = -ax


def Rflex(deg):
    return Rm(math.radians(deg), ax)


# ---------- bicepsz geometria ----------
BL, BS = verts(objs['bl']), verts(objs['bs'])
allm = np.vstack([BL, BS])
zl = BL[:, 2]
I0 = BL[zl < zl.min() + 6].mean(0)                      # tuberositas radii
OL = BL[BL[:, 2] > BL[:, 2].max() - 4].mean(0)           # tuberculum supraglenoidale
OS = BS[BS[:, 2] > BS[:, 2].max() - 4].mean(0)           # processus coracoideus
J0 = allm[(allm[:, 2] > 1255) & (allm[:, 2] < 1270)].mean(0)   # a has felső vége (rögzített pont)
A0 = I0 - J0; L0 = np.linalg.norm(A0); a0 = A0 / L0
ST = 0.80                                                 # e fölött ín (distalis)


def frame_param(V):
    s = (V - J0) @ a0 / L0
    r = V - (J0 + np.outer(s, A0))
    return s, r


PAR = {k: frame_param(verts(objs[k])) for k in MUS}

# ín anyag a disztális részre és a hosszú fej proximális inára
for k in MUS:
    s, r = PAR[k]
    me = objs[k].data
    for p in me.polygons:
        sm = np.mean([s[i] for i in p.vertices])
        p.material_index = 1 if (sm > ST + 0.02) or (k == 'bl' and sm < -0.25) else 0

REST = {k: verts(o) for k, o in objs.items()}


def rot_between(a, b):
    v = np.cross(a, b); c = float(a @ b)
    if np.linalg.norm(v) < 1e-9: return np.eye(3)
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx * (1 / (1 + c))


def pose_muscle(k, deg):
    s, r = PAR[k]; V = REST[k].copy()
    I = C + Rflex(deg) @ (I0 - C); A = I - J0; L = np.linalg.norm(A); a = A / L
    Q = rot_between(a0, a)
    Lt = (1 - ST) * L0; Lb0 = ST * L0; Lb = L - Lt
    k_ax = Lb / Lb0
    bulge = (Lb0 / Lb) ** 0.5
    out = V.copy()
    m = s >= 0
    sp = np.where(s[m] <= ST, s[m] * L0 * k_ax, Lb + (s[m] - ST) * L0)       # tengely menti hossz (mm)
    prof = np.clip(np.sin(np.pi * np.clip(s[m] / ST, 0, 1)), 0, 1) ** 0.7
    rad = 1 + (bulge - 1) * prof * 1.25
    newp = J0 + np.outer(sp, a) + (r[m] @ Q.T) * rad[:, None]
    # átmenet a rögzített felső rész felé
    w = np.clip(s[m] / 0.12, 0, 1)[:, None]
    out[m] = V[m] * (1 - w) + newp * w
    return out


def set_verts(o, V):
    o.data.vertices.foreach_set('co', V.reshape(-1)); o.data.update()


# eredés/tapadás foltok: a csont közeli lapjai külön anyagot kapnak
def patch(o, pts, rad, m):
    V = REST[o.name]; o.data.materials.append(m); idx = len(o.data.materials) - 1
    near = np.zeros(len(V), bool)
    for p in pts: near |= np.linalg.norm(V - p, axis=1) < rad
    for p in o.data.polygons:
        if sum(near[i] for i in p.vertices) >= 2: p.material_index = idx


BARE = os.environ.get('BARE') == '1'
if not BARE:
    patch(objs['sca'], [OL, OS], 9.0, M_ORG)
    patch(objs['rad'], [I0], 11.0, M_INS)
else:
    for k in MUS: objs[k].hide_render = True

MOV = [o for k, o in objs.items() if k in FORE or k.startswith('hand')]


def pose(deg):
    R = Rflex(deg)
    M = Matrix.Translation(Vector(C)) @ Matrix(R.tolist()).to_4x4() @ Matrix.Translation(Vector(-C))
    for o in MOV: o.matrix_world = M
    for k in MUS: set_verts(objs[k], pose_muscle(k, deg))


# ---------- kamera, fény, render ----------
tgt = Vector((-190.0, -100.0, 1135.0))
CX, CY = [float(x) for x in os.environ.get('CAMXY', '-850,-800').split(',')]
cam_d = bpy.data.cameras.new('cam'); cam_d.lens = 66; cam_d.sensor_width = 36; cam_d.clip_start = 5; cam_d.clip_end = 20000
cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam.location = tgt + Vector((CX, CY, 300.0))
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam_d.shift_x = 0.10; cam_d.shift_y = -0.02

w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 0.6 if not FLAT else 1.0
if not FLAT:
    L1 = bpy.data.lights.new('key', 'SUN'); L1.energy = 2.6; L1.angle = math.radians(25)
    lo = bpy.data.objects.new('key', L1); sc.collection.objects.link(lo)
    lo.rotation_euler = (math.radians(50), math.radians(-25), math.radians(-35))
    L2 = bpy.data.lights.new('fill', 'SUN'); L2.energy = 0.8; L2.angle = math.radians(60)
    lo2 = bpy.data.objects.new('fill', L2); sc.collection.objects.link(lo2)
    lo2.rotation_euler = (math.radians(70), math.radians(30), math.radians(140))

sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = 24 if not FLAT else 4
sc.cycles.use_denoising = not FLAT
sc.cycles.max_bounces = 2
sc.render.resolution_x = sc.render.resolution_y = RES
sc.render.film_transparent = True
sc.view_settings.view_transform = 'Standard'
sc.render.use_freestyle = True
sc.render.line_thickness_mode = 'ABSOLUTE'
sc.render.line_thickness = 1.15
vl = sc.view_layers[0]; fs = vl.freestyle_settings
fs.crease_angle = math.radians(128)
ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new('ls')
if ls.linestyle is None: ls.linestyle = bpy.data.linestyles.new('st')
ls.select_by_visibility = True; ls.select_by_edge_types = True
ls.select_silhouette = True; ls.select_border = True; ls.select_crease = not FLAT
ls.linestyle.color = (0.17, 0.17, 0.18); ls.linestyle.thickness = 1.15 if not FLAT else 1.4
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
if FLAT:
    # sík színek: emisszió, fény nélkül
    for m in bpy.data.materials:
        nt = m.node_tree; b = nt.nodes['Principled BSDF']
        col = b.inputs['Base Color'].default_value[:]
        em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = col
        nt.links.new(em.outputs[0], nt.nodes['Material Output'].inputs[0])
    sc.view_settings.view_transform = 'Standard'
    # oldalnézet, ortografikus
    cam_d.type = 'ORTHO'; cam_d.ortho_scale = 620; cam_d.shift_x = 0; cam_d.shift_y = 0
    for k, o in objs.items():
        if k.startswith('rib') or k.startswith('v') or k in ('cc', 'man', 'stb', 'xip'): o.hide_render = True
    cam.location = Vector((-900.0, -170.0, 1090.0))
    cam.rotation_euler = (math.radians(90), 0, math.radians(-90))

def px(p):
    v = world_to_camera_view(sc, cam, Vector(p)); return [round(v.x * RES, 1), round((1 - v.y) * RES, 1)]


def slab_mean(V, lo, hi, axis=2):
    a, b = V[:, axis].min(), V[:, axis].max()
    m = (V[:, axis] >= a + (b - a) * lo) & (V[:, axis] <= a + (b - a) * hi)
    return V[m].mean(0)


bpy.context.view_layer.update()
if os.environ.get('PROJ') == '1':
    # csak a feliratok horgonypontjai, renderelés nélkül
    HANDV = np.vstack([REST['hand%d' % i] for i in range(len(HAND))])
    fixed = {'sca': slab_mean(REST['sca'], 0.35, 0.75), 'cla': REST['cla'].mean(0), 'hum': slab_mean(REST['hum'], 0.3, 0.6),
             'caput': slab_mean(REST['hum'], 0.9, 1.0), 'cor': OS, 'rib': REST['rib4'].mean(0), 'stb': REST['stb'].mean(0),
             'cc': REST['cc'].mean(0)}
    moving = {'rad': slab_mean(REST['rad'], 0.45, 0.65), 'uln': slab_mean(REST['uln'], 0.5, 0.7), 'olec': slab_mean(REST['uln'], 0.97, 1.0),
              'hand': HANDV.mean(0)}
    out = {k: [] for k in list(fixed) + list(moving) + ['mus']}
    for i in range(N):
        R = Rflex(ANG[i]); I = C + R @ (I0 - C)
        for k, p in fixed.items(): out[k].append(px(p))
        for k, p in moving.items(): out[k].append(px(C + R @ (p - C)))
        out['mus'].append(px(J0 + 0.42 * (I - J0)))
    json.dump(out, open(os.path.join(OUT, 'labels.json'), 'w'))
    print('labels ok'); sys.exit(0)

meta = {'n': N, 'ang': ANG, 'res': RES, 'org': [], 'ins': []}
frames = ONLY or list(range(N))
for i in frames:
    deg = ANG[i]; pose(deg)
    bpy.context.view_layer.update()
    I = C + Rflex(deg) @ (I0 - C)
    meta['org'].append([px(OL), px(OS)]); meta['ins'].append(px(I))
    sc.render.filepath = os.path.join(OUT, 'f%02d.png' % i)
    bpy.ops.render.render(write_still=True)
    print('frame', i, deg, flush=True)
json.dump(meta, open(os.path.join(OUT, 'meta.json'), 'w'))
print('C', C.round(1), 'ax', ax.round(3), 'I0', I0.round(1), 'OL', OL.round(1), 'OS', OS.round(1), 'J0', J0.round(1))
