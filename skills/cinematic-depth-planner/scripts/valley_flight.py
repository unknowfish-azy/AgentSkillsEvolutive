"""Render a camera flight over a misty river valley, for a scroll-scrubbed 3D chapter.

    blender -b --factory-startup -P valley_flight.py -- --out <frames_dir> [--frames 96] [--still 48]

Then encode with every frame a keyframe, so scrubbing stays smooth:
    ffmpeg -framerate 24 -i <frames_dir>/%04d.png -c:v libvpx-vp9 -g 1 -b:v 0 -crf 36 flight.webm

Everything is generated from code; there are no external assets.
Tune SEED, the colours and MESAS to get a different place.
"""
import argparse
import math
import random
import sys

import bpy
import numpy as np
from mathutils import Vector, noise

SEED = 7
FOG = (0.23, 0.24, 0.22)        # linear colour of distant haze
SKY_TOP = (0.065, 0.085, 0.095)
SKY_HORIZON = (0.52, 0.43, 0.31)
# x, y, radius, height of each flat-topped hill
MESAS = [(-46, 40, 20, 19), (40, 22, 17, 23), (58, 96, 26, 27), (-62, 128, 30, 30),
         (-30, 190, 22, 22), (34, 205, 28, 34), (-95, 250, 40, 42), (80, 275, 45, 38)]

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--frames", type=int, default=96)
ap.add_argument("--still", type=int, help="render only this frame, for look development")
args = ap.parse_args(argv)

random.seed(SEED)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def fbm(x, y, scale, octaves=4):
    v, amp, f = 0.0, 0.5, scale
    for _ in range(octaves):
        v += amp * noise.noise(Vector((x * f, y * f, SEED * 0.37)))
        amp *= 0.5
        f *= 2.05
    return v


def river_x(y):
    return 11 * math.sin(y / 23.0) + 5 * math.sin(y / 9.5 + 1.3) - 3


def height(x, y):
    d = abs(x - river_x(y))
    h = 0.5 + max(0.0, fbm(x, y, 0.035) + 0.15) * 7 * smooth(3, 28, d)
    h += smooth(35, 130, abs(x)) * 14 * (0.7 + fbm(x, y, 0.018))
    wobble = fbm(x, y, 0.09, 3) * 11
    for cx, cy, r, mh in MESAS:
        dist = math.hypot(x - cx, (y - cy) * 0.85) + wobble
        top = mh * (1 + fbm(x, y, 0.12, 3) * 0.16)
        h = max(h, top * smooth(r + 7, r - 4, dist))
    width = 1.5 + 1.0 * (1 - smooth(0, 180, y))
    return h - (h + 0.8) * smooth(width + 2.2, width, d)


# ---------- materials: every surface fades into the same distance haze ----------
def material(name, color, var=0.35, scale=0.25, rough=1.0, fog_k=0.0062, shore=None, stretch=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    n, link = nt.nodes, nt.links.new
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    geo = n.new("ShaderNodeNewGeometry")
    tex = n.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = 6
    squash = n.new("ShaderNodeMapping")
    squash.inputs["Scale"].default_value = (1.0, 1.0, stretch)   # < 1 gives vertical streaks on cliffs
    link(geo.outputs["Position"], squash.inputs["Vector"])
    link(squash.outputs[0], tex.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (*[c * (1 - var) for c in color], 1)
    ramp.color_ramp.elements[1].position = 0.68
    ramp.color_ramp.elements[1].color = (*[min(1, c * (1 + var * 2)) for c in color], 1)
    link(tex.outputs["Fac"], ramp.inputs["Fac"])
    bsdf = n.new("ShaderNodeBsdfPrincipled")
    if shore is None:
        link(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    else:   # blend to a muddy bank by height, so the shoreline has no stair steps
        xyz = n.new("ShaderNodeSeparateXYZ")
        link(geo.outputs["Position"], xyz.inputs[0])
        band = n.new("ShaderNodeMapRange")
        band.inputs["From Min"].default_value = 0.1
        band.inputs["From Max"].default_value = 0.6
        link(xyz.outputs["Z"], band.inputs["Value"])
        blend = n.new("ShaderNodeMix")
        blend.data_type = "RGBA"
        blend.inputs[6].default_value = (*shore, 1)
        link(band.outputs[0], blend.inputs[0])
        link(ramp.outputs["Color"], blend.inputs[7])
        link(blend.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Specular IOR Level"].default_value = 0.5 if rough < 0.5 else 0.1

    def math_node(op, a, b=None):
        node = n.new("ShaderNodeMath")
        node.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                node.inputs[i].default_value = v
            else:
                link(v, node.inputs[i])
        return node.outputs[0]

    cam = n.new("ShaderNodeCameraData")
    sep = n.new("ShaderNodeSeparateXYZ")
    link(geo.outputs["Position"], sep.inputs[0])
    patches = n.new("ShaderNodeTexNoise")
    patches.inputs["Scale"].default_value = 0.035
    patches.inputs["Detail"].default_value = 5
    link(geo.outputs["Position"], patches.inputs["Vector"])
    # haze = distance falloff + low-lying mist banks near the valley floor
    far = math_node("SUBTRACT", 1.0, math_node("EXPONENT", math_node(
        "MULTIPLY", math_node("MAXIMUM", math_node("SUBTRACT", cam.outputs["View Distance"], 45), 0.0), -fog_k)))
    low = math_node("MAXIMUM", math_node("SUBTRACT", 1.0, math_node("DIVIDE", sep.outputs["Z"], 9.0)), 0.0)
    bank = math_node("MAXIMUM", math_node("MULTIPLY", math_node("SUBTRACT", patches.outputs["Fac"], 0.47), 5.0), 0.0)
    near_fade = math_node("MINIMUM", math_node("DIVIDE", cam.outputs["View Distance"], 160.0), 1.0)
    mist = math_node("MULTIPLY", math_node("MULTIPLY", low, bank), near_fade)
    fac = math_node("MINIMUM", math_node("ADD", far, mist), 0.97)
    emit = n.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*FOG, 1)
    mix = n.new("ShaderNodeMixShader")
    link(fac, mix.inputs[0])
    link(bsdf.outputs[0], mix.inputs[1])
    link(emit.outputs[0], mix.inputs[2])
    link(mix.outputs[0], out.inputs["Surface"])
    return m


# ---------- terrain ----------
NX, NY = 520, 760
xs = np.linspace(-170, 170, NX)
ys = np.linspace(-30, 400, NY)
zs = np.array([[height(x, y) for x in xs] for y in ys])
verts = [(float(x), float(y), float(zs[j, i])) for j, y in enumerate(ys) for i, x in enumerate(xs)]
faces = [(j * NX + i, j * NX + i + 1, (j + 1) * NX + i + 1, (j + 1) * NX + i)
         for j in range(NY - 1) for i in range(NX - 1)]
mesh = bpy.data.meshes.new("land")
mesh.from_pydata(verts, [], faces)
mesh.materials.append(material("grass", (0.030, 0.062, 0.012), 0.5, 0.18, shore=(0.12, 0.085, 0.05)))
mesh.materials.append(material("rock", (0.045, 0.040, 0.032), 0.7, 0.55, stretch=0.16))
gy, gx = np.gradient(zs, ys[1] - ys[0], xs[1] - xs[0])
slope = np.hypot(gx, gy)
for p in mesh.polygons:
    j, i = divmod(p.index, NX - 1)
    p.material_index = 1 if slope[j, i] > 1.1 and zs[j, i] > 1.5 else 0
    p.use_smooth = True
scene.collection.objects.link(bpy.data.objects.new("land", mesh))

# ---------- river ----------
water = bpy.data.meshes.new("water")
water.from_pydata([(-170, -30, 0), (170, -30, 0), (170, 400, 0), (-170, 400, 0)], [], [(0, 1, 2, 3)])
water.materials.append(material("water", (0.23, 0.17, 0.10), 0.2, 0.06, rough=0.12))
scene.collection.objects.link(bpy.data.objects.new("water", water))


# ---------- trees: a few lumpy crowns, instanced ----------
def crown(name, color):
    import bmesh
    bm = bmesh.new()
    for _ in range(22):
        off = Vector((random.uniform(-.8, .8), random.uniform(-.8, .8), random.uniform(0, .9)))
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=random.uniform(.24, .48))
        for v in res["verts"]:
            v.co *= 1 + noise.noise(v.co * 5 + off) * 0.55
            v.co += off
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material(name, color, 0.45, 2.6))
    return me


crowns = [crown("c%d" % i, c) for i, c in enumerate(
    [(0.014, 0.036, 0.008), (0.026, 0.058, 0.010), (0.010, 0.026, 0.009), (0.040, 0.062, 0.012)])]
trees = bpy.data.collections.new("trees")
scene.collection.children.link(trees)
count = 0
while count < 34000:
    x = random.triangular(-150, 150, 0)
    y = random.triangular(-25, 340, 20)
    i = int((x - xs[0]) / (xs[1] - xs[0]))
    j = int((y - ys[0]) / (ys[1] - ys[0]))
    z = zs[j, i]
    if z < 0.55 or slope[j, i] > 1.6:
        continue
    if fbm(x, y, 0.06, 3) < -0.04 and z < 8:   # clearings on the valley floor
        continue
    o = bpy.data.objects.new("t", crowns[random.randrange(len(crowns))])
    s = random.uniform(0.45, 1.05)
    o.location = (x, y, float(z) + s * 0.1)
    o.scale = (s, s, s * random.uniform(0.7, 1.35))
    o.rotation_euler.z = random.uniform(0, 6.28)
    trees.objects.link(o)
    count += 1

# ---------- sky ----------
world = bpy.data.worlds.new("sky")
scene.world = world
world.use_nodes = True
nt = world.node_tree
n, link = nt.nodes, nt.links.new
n.clear()
tc = n.new("ShaderNodeTexCoord")
sep = n.new("ShaderNodeSeparateXYZ")
link(tc.outputs["Generated"], sep.inputs[0])
ramp = n.new("ShaderNodeValToRGB")
els = ramp.color_ramp.elements
els[0].position, els[0].color = 0.0, (*FOG, 1)
els[1].position, els[1].color = 0.055, (*SKY_HORIZON, 1)
for pos, col in ((0.16, (0.20, 0.20, 0.19, 1)), (0.45, (*SKY_TOP, 1))):
    els.new(pos).color = col
link(sep.outputs["Z"], ramp.inputs["Fac"])
stretch = n.new("ShaderNodeMapping")
stretch.inputs["Scale"].default_value = (1.4, 1.4, 7.0)
link(tc.outputs["Generated"], stretch.inputs["Vector"])
clouds = n.new("ShaderNodeTexNoise")
clouds.inputs["Scale"].default_value = 1.8
clouds.inputs["Detail"].default_value = 8
clouds.inputs["Roughness"].default_value = 0.62
link(stretch.outputs[0], clouds.inputs["Vector"])
shade = n.new("ShaderNodeMapRange")
shade.inputs["From Min"].default_value = 0.35
shade.inputs["From Max"].default_value = 0.68
shade.inputs["To Min"].default_value = 0.55
shade.inputs["To Max"].default_value = 1.55
link(clouds.outputs["Fac"], shade.inputs["Value"])
mul = n.new("ShaderNodeVectorMath")
mul.operation = "SCALE"
link(ramp.outputs["Color"], mul.inputs[0])
link(shade.outputs[0], mul.inputs["Scale"])
bg = n.new("ShaderNodeBackground")
link(mul.outputs[0], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 1.15
out = n.new("ShaderNodeOutputWorld")
link(bg.outputs[0], out.inputs["Surface"])

sun = bpy.data.lights.new("sun", "SUN")
sun.energy = 2.6
sun.color = (1.0, 0.86, 0.66)
sun.angle = math.radians(6)
so = bpy.data.objects.new("sun", sun)
so.rotation_euler = (math.radians(62), 0, math.radians(-52))
scene.collection.objects.link(so)

# ---------- camera flight ----------
cam = bpy.data.cameras.new("cam")
cam.lens = 28
co = bpy.data.objects.new("cam", cam)
scene.collection.objects.link(co)
scene.camera = co
aim = bpy.data.objects.new("aim", None)
scene.collection.objects.link(aim)
con = co.constraints.new("TRACK_TO")
con.target = aim
con.track_axis, con.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
scene.frame_start, scene.frame_end = 1, args.frames
for f in range(1, args.frames + 1):
    t = (f - 1) / max(1, args.frames - 1)
    e = t * t * (3 - 2 * t) * 0.5 + t * 0.5
    co.location = (-2 + 6 * e, -26 + 62 * e, 33 - 14 * e)
    aim.location = (-1 + 2 * e, 55 + 80 * e, 10 + 1 * e)
    co.keyframe_insert("location", frame=f)
    aim.keyframe_insert("location", frame=f)

r = scene.render
r.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
for kind in ("OPTIX", "CUDA", "HIP", "METAL"):
    try:
        prefs.compute_device_type = kind
    except TypeError:
        continue
    prefs.get_devices()
    found = [d for d in prefs.devices if d.type == kind]
    if found:
        for d in prefs.devices:
            d.use = d.type == kind
        scene.cycles.device = "GPU"
        break
scene.cycles.samples = 40
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 3
r.use_persistent_data = True
r.resolution_x, r.resolution_y = 1280, 720
scene.view_settings.view_transform = "AgX"
r.image_settings.file_format = "PNG"

if args.still:
    scene.frame_set(args.still)
    r.filepath = f"{args.out}/still_{args.still:04d}.png"
    bpy.ops.render.render(write_still=True)
else:
    r.filepath = f"{args.out}/"
    bpy.ops.render.render(animation=True)
