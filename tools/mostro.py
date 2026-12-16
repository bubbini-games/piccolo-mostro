# Rende il Piccolo Mostro in peluche (pelo vero, Cycles). Uso: python3 mostro.py <mood> <out.png> [res] [samples] [strands]
import bpy, bmesh, math, sys
from mathutils import Vector

mood, out = sys.argv[1], sys.argv[2]
RES = int(sys.argv[3]) if len(sys.argv) > 3 else 640
SPP = int(sys.argv[4]) if len(sys.argv) > 4 else 64
STRANDS = int(sys.argv[5]) if len(sys.argv) > 5 else 40000

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def ball(loc, r, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=r, location=loc)
    o = bpy.context.active_object; o.scale = scale; return o

# ---- corpo: palla + orecchie + braccine + piedi, fusi in un solo pezzo morbido
parts = [ball((0, 0, 0), 1.0, (1.04, 0.95, 0.94)),
         ball((-0.6, 0.05, 0.8), 0.31), ball((0.6, 0.05, 0.8), 0.31),
         ball((-1.0, -0.05, -0.12), 0.3, (1, 1, 1.1)), ball((1.0, -0.05, -0.12), 0.3, (1, 1, 1.1)),
         ball((-0.44, -0.2, -0.86), 0.3, (1.05, 1.15, 0.8)), ball((0.44, -0.2, -0.86), 0.3, (1.05, 1.15, 0.8))]
bpy.ops.object.select_all(action='DESELECT')
for p in parts: p.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()
body = bpy.context.active_object
m = body.modifiers.new("r", 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = 0.035
bpy.ops.object.modifier_apply(modifier="r")
m = body.modifiers.new("s", 'SMOOTH'); m.factor = 1.0; m.iterations = 25
bpy.ops.object.modifier_apply(modifier="s")
bpy.ops.object.shade_smooth()

def surf(x, z, out_=0.0):
    """punto sulla faccia frontale del corpo (raggio lungo -Y)"""
    ok, loc, nrm, _ = body.ray_cast(Vector((x, -3, z)), Vector((0, 1, 0)))
    return loc + nrm * out_ if ok else Vector((x, -1, z))

EYE_X, EYE_Z = 0.34, 0.2
eye_on = mood not in ("sleep", "love")

# ---- dove cresce il pelo: niente sugli occhi e sulla bocca, pelo corto sul muso
dens = body.vertex_groups.new(name="dens"); leng = body.vertex_groups.new(name="leng")
holes = [(Vector((sx * EYE_X, -1, EYE_Z)), 0.19) for sx in (-1, 1)] + [(Vector((0, -1, -0.12)), 0.13)]
for v in body.data.vertices:
    p = v.co
    d = 1.0
    for c, r in holes:
        if p.y < -0.4:
            dist = math.hypot(p.x - c.x, p.z - c.z)
            d = min(d, max(0.0, min(1.0, (dist - r) / 0.08)))
    face = math.hypot(p.x / 0.75, (p.z - 0.02) / 0.55) if p.y < -0.3 else 9
    l = 0.6 + 0.4 * max(0.0, min(1.0, (face - 0.7) / 0.5))
    dens.add([v.index], d, 'REPLACE'); leng.add([v.index], l, 'REPLACE')

# ---- pelo
ps = body.modifiers.new("fur", 'PARTICLE_SYSTEM').particle_system
st = ps.settings
st.type = 'HAIR'; st.count = STRANDS; st.hair_length = 0.085; st.hair_step = 5
st.use_advanced_hair = False; st.emit_from = 'FACE'; st.use_even_distribution = True
st.child_type = 'INTERPOLATED'; st.child_percent = 6; st.rendered_child_count = 6
st.clump_factor = 0.1; st.roughness_1 = 0.008; st.roughness_endpoint = 0.01; st.roughness_2 = 0.004; st.child_radius = 0.03
st.root_radius = 1.0; st.tip_radius = 0.15; st.radius_scale = 0.0042
st.tangent_factor = 0.0; st.hair_length = 0.085
st.factor_random = 0.08
ps.vertex_group_density = "dens"; ps.vertex_group_length = "leng"

# ---- materiali
def mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; return m, m.node_tree

FUR = (1.0, 0.42, 0.13); BELLY = (1.0, 0.74, 0.52); BLUSH = (0.95, 0.22, 0.25)
fm, t = mat("fur"); N, L = t.nodes, t.links
for n in list(N): N.remove(n)
o = N.new('ShaderNodeOutputMaterial')
hair = N.new('ShaderNodeBsdfPrincipled')
hair.inputs['Roughness'].default_value = 0.65; hair.inputs['Sheen Weight'].default_value = 0.4
hair.inputs['Sheen Tint'].default_value = (1, 0.85, 0.7, 1); hair.inputs['Specular IOR Level'].default_value = 0.3
tc = N.new('ShaderNodeTexCoord')
def blob(center, scale, soft):  # 1 dentro un ellissoide, 0 fuori, bordo morbido
    mp = N.new('ShaderNodeMapping'); mp.inputs['Location'].default_value = [-c / s for c, s in zip(center, scale)]
    mp.inputs['Scale'].default_value = [1 / s for s in scale]
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L.new(mp.outputs['Vector'], ln.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 1.0; mr.inputs['From Max'].default_value = 1.0 - soft
    L.new(ln.outputs['Value'], mr.inputs['Value']); return mr.outputs['Result']
belly = blob((0, -0.8, -0.52), (0.5, 0.5, 0.38), 0.9)
blush_amt = 1.0 if mood == "love" else 0.7
cheeks = [blob((sx * 0.56, -0.75, -0.04), (0.17, 0.3, 0.13), 0.9) for sx in (-1, 1)]
mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'
mx.inputs['A'].default_value = (*FUR, 1); mx.inputs['B'].default_value = (*BELLY, 1)
L.new(belly, mx.inputs['Factor'])
cur = mx.outputs['Result']
for ch in cheeks:
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = blush_amt
    L.new(ch, mul.inputs[0])
    m2 = N.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.inputs['B'].default_value = (*BLUSH, 1)
    L.new(mul.outputs[0], m2.inputs['Factor']); L.new(cur, m2.inputs['A']); cur = m2.outputs['Result']
# punte un po' piu' chiare: pelo che prende luce
hi = N.new('ShaderNodeHairInfo')
m3 = N.new('ShaderNodeMix'); m3.data_type = 'RGBA'; m3.inputs['B'].default_value = (1.0, 0.86, 0.72, 1)
pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 3.0
L.new(hi.outputs['Intercept'], pw.inputs[0])
sc_ = N.new('ShaderNodeMath'); sc_.operation = 'MULTIPLY'; sc_.inputs[1].default_value = 0.35
L.new(pw.outputs[0], sc_.inputs[0]); L.new(sc_.outputs[0], m3.inputs['Factor']); L.new(cur, m3.inputs['A'])
L.new(m3.outputs['Result'], hair.inputs['Base Color'])
L.new(hair.outputs[0], o.inputs['Surface'])
skin, t = mat("skin"); b = t.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (*FUR, 1); b.inputs['Roughness'].default_value = 0.8
b.inputs['Subsurface Weight'].default_value = 0.3; b.inputs['Subsurface Radius'].default_value = (0.4, 0.15, 0.08)
body.data.materials.append(skin); body.data.materials.append(fm); st.material = 2

def simple(name, col, rough, emit=0.0):
    m, t = mat(name); b = t.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = 0.6 if rough < 0.3 else 0
    if emit: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    return m
WHITE = simple("white", (0.95, 0.94, 0.92), 0.15); IRIS = simple("iris", (0.05, 0.025, 0.015), 0.08)
SHINE = simple("shine", (1, 1, 1), 0.5, 6.0); DARK = simple("dark", (0.12, 0.03, 0.03), 0.5)
TONGUE = simple("tongue", (0.9, 0.3, 0.32), 0.45)

def put(o, m):
    o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o

def arc(pts, r=0.022, m=DARK):
    cu = bpy.data.curves.new("arc", 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 6
    cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (*p, 1)
    ob = bpy.data.objects.new("arc", cu); sc.collection.objects.link(ob); cu.materials.append(m); return ob

def curve_on_face(cx, cz, w, bend, n=24, lift=0.03):
    pts = []
    for i in range(n + 1):
        u = -1 + 2 * i / n
        pts.append(surf(cx + u * w, cz + bend * (1 - u * u), lift))
    return pts

# ---- occhi
for sx in (-1, 1):
    x = sx * EYE_X
    if eye_on:
        c = surf(x, EYE_Z, -0.02)
        put(ball(c, 0.185, (1, 0.75, 1.05)), WHITE)
        put(ball(c + Vector((sx * 0.012, -0.1, -0.01)), 0.11, (1, 0.6, 1.08)), IRIS)
        put(ball(c + Vector((sx * 0.012 - 0.04, -0.175, 0.055)), 0.032), SHINE)
        if mood == "sulk":  # sopracciglia tristi
            arc([surf(x + sx * u * 0.12, EYE_Z + 0.24 + u * 0.06, 0.05) for u in (-1, -0.5, 0, 0.5, 1)], 0.018)
    else:
        bend = 0.07 if mood == "love" else -0.05   # love: ^ ^ felici, sleep: chiusi all'ingiu'
        arc(curve_on_face(x, EYE_Z - (0.02 if mood == "love" else 0.0), 0.12, bend), 0.026)

# ---- bocca
MZ = -0.12
if mood in ("happy", "love"):
    arc(curve_on_face(0, MZ + 0.04, 0.13, -0.07), 0.022)
elif mood == "fine":
    arc(curve_on_face(0, MZ + 0.02, 0.08, -0.035), 0.02)
elif mood == "sulk":
    arc(curve_on_face(0, MZ - 0.04, 0.09, 0.045), 0.02)
elif mood == "hungry":
    c = surf(0, MZ - 0.02, -0.035)
    put(ball(c, 0.13, (1.1, 0.5, 0.95)), DARK)
    put(ball(c + Vector((0, -0.03, -0.05)), 0.06, (1.2, 0.5, 0.6)), TONGUE)
elif mood == "sleep":
    c = surf(0, MZ, -0.02); put(ball(c, 0.04, (1, 0.5, 1.2)), DARK)

# ---- ombra a terra (solo l'ombra resta, sfondo trasparente)


# ---- luci morbide da studio
def area(loc, power, size, col=(1, 1, 1)):
    ld = bpy.data.lights.new("a", 'AREA'); ld.energy = power; ld.size = size; ld.color = col
    ob = bpy.data.objects.new("a", ld); sc.collection.objects.link(ob); ob.location = loc
    d = Vector((0, 0, 0)) - Vector(loc); ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
area((-3, -4, 4), 700, 4, (1, 0.96, 0.9))
area((4, -3, 1), 250, 4, (0.9, 0.94, 1))
area((1.5, 4, 3.5), 1100, 3, (1, 0.9, 0.8))
area((0, -3, -1.5), 80, 4)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (1, 0.95, 0.9, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.8

# ---- camera: inquadratura uguale alle immagini vecchie (gli accessori ci si appoggiano)
cd = bpy.data.cameras.new("c"); cd.type = 'ORTHO'; cd.ortho_scale = 4.7
cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0, -10, 0.85); cam.rotation_euler = (math.radians(90 - 3), 0, 0)
cam.location.z = 0.0 + 10 * math.tan(math.radians(3)) - 0.08

sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP
sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.resolution_x = sc.render.resolution_y = RES; sc.render.film_transparent = True
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
