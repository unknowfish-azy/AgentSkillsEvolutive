"""Three camera moves over one procedural dune field, for scroll-scrubbed 3D chapters.

    blender -b --factory-startup -P dune_flight.py -- --shot dawn|night|grid --out <dir>
        [--frames 96] [--still 40] [--width 2560]

Encode each shot with every frame a keyframe:
    ffmpeg -framerate 24 -i <dir>/%04d.png -c:v libvpx-vp9 -g 1 -b:v 0 -crf 36 -an shot.webm

Dunes, sky and star trails are generated from code; the caravan uses the cutouts in sprites/.
"""
import argparse
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector

ap = argparse.ArgumentParser()
ap.add_argument("--shot", choices=("dawn", "night", "grid"), required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--frames", type=int, default=96)
ap.add_argument("--still", type=int)
ap.add_argument("--width", type=int, default=2560)
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
SHOT = args.shot
random.seed(11)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


# ---------- dune height field ----------
def vnoise(x, y, scale, seed):
    x, y = np.asarray(x) * scale, np.asarray(y) * scale
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    xf, yf = x - xi, y - yi
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)

    def h(i, j):
        n = np.sin(i * 127.1 + j * 311.7 + seed * 74.7) * 43758.5453
        return n - np.floor(n)

    return ((h(xi, yi) * (1 - u) + h(xi + 1, yi) * u) * (1 - v)
            + (h(xi, yi + 1) * (1 - u) + h(xi + 1, yi + 1) * u) * v)


def crests(x, y, angle, length, warp, seed):
    """Asymmetric dune profile: long windward ramp, sharp crest, short slip face."""
    p = (x * math.cos(angle) + y * math.sin(angle)) / length
    p = p + (vnoise(x, y, 1 / (length * 1.1), seed) - 0.5) * warp + (vnoise(x, y, 1 / (length * .45), seed + 1) - .5) * warp * .35
    t = p - np.floor(p)
    k = 0.72
    up = (t / k) ** 1.5
    down = ((1 - t) / (1 - k)) ** 1.25
    return np.where(t < k, up, down)


def caravan_y(x):
    return 84.0 - 0.1 * x


def height(x, y):
    amp = 0.35 + 1.3 * vnoise(x, y, 1 / 120.0, 3)
    h = crests(x, y, 0.55, 62.0, 1.5, 1) * 10.0 * amp
    h += crests(x, y, 1.15, 27.0, 1.3, 5) * 2.2 * vnoise(x, y, 1 / 45.0, 9)
    h += (vnoise(x, y, 1 / 9.0, 13) - 0.5) * 0.35
    h = h + np.clip((y - 230) / 200.0, 0, 1) * 9
    if SHOT != "grid":
        # one ridge across the view for the caravan: gentle toward the camera, steep behind
        d = y - caravan_y(x)
        ends = np.clip((x + 50) / 28.0, 0, 1) * np.clip((46 - x) / 30.0, 0, 1)
        ends = ends * ends * (3 - 2 * ends)
        ridge = (8.6 + 0.5 * np.sin(x / 7.0)) * ends - np.where(d < 0, -d * 0.2, d * 0.6)
        h = np.maximum(h, ridge + (vnoise(x, y, 1 / 9.0, 13) - 0.5) * 0.2)
    return h



NX, NY = 900, 1150
xs = np.linspace(-260, 260, NX)
ys = np.linspace(-40, 520, NY)
gx, gy = np.meshgrid(xs, ys)
zs = height(gx, gy)


# ---------- node helpers ----------
def new_material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m, m.node_tree.nodes, m.node_tree.links.new


def math_node(n, link, op, a, b=None):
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


def hazed(n, link, shader, color, k, start=60.0):
    """Mix a surface into the distance haze."""
    cam = n.new("ShaderNodeCameraData")
    d = math_node(n, link, "MAXIMUM", math_node(n, link, "SUBTRACT", cam.outputs["View Distance"], start), 0.0)
    fac = math_node(n, link, "SUBTRACT", 1.0, math_node(n, link, "EXPONENT", math_node(n, link, "MULTIPLY", d, -k)))
    emit = n.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*color, 1)
    mix = n.new("ShaderNodeMixShader")
    link(math_node(n, link, "MINIMUM", fac, 0.93), mix.inputs[0])
    link(shader, mix.inputs[1])
    link(emit.outputs[0], mix.inputs[2])
    out = n.new("ShaderNodeOutputMaterial")
    link(mix.outputs[0], out.inputs["Surface"])


LOOK = {
    "dawn": dict(haze=(0.20, 0.095, 0.055), k=0.0042, sand=(0.42, 0.18, 0.055),
                 sky=[(0.0, (0.20, 0.095, 0.055)), (0.03, (0.85, 0.40, 0.14)), (0.09, (0.21, 0.105, 0.085)),
                      (0.22, (0.040, 0.042, 0.068)), (0.60, (0.012, 0.018, 0.040))]),
    "night": dict(haze=(0.010, 0.016, 0.034), k=0.0040, sand=(0.17, 0.14, 0.13),
                  sky=[(0.0, (0.020, 0.032, 0.068)), (0.12, (0.010, 0.018, 0.048)), (0.55, (0.002, 0.004, 0.016))]),
    "grid": dict(haze=(0.060, 0.050, 0.130), k=0.0060, sand=(0.008, 0.007, 0.018),
                 sky=[(0.0, (0.060, 0.050, 0.130)), (0.05, (0.34, 0.20, 0.30)), (0.14, (0.070, 0.060, 0.160)),
                      (0.55, (0.004, 0.006, 0.028))]),
}[SHOT]


def sand_material():
    m, n, link = new_material("sand")
    geo = n.new("ShaderNodeNewGeometry")
    tone = n.new("ShaderNodeTexNoise")
    tone.inputs["Scale"].default_value = 0.05
    tone.inputs["Detail"].default_value = 8
    link(geo.outputs["Position"], tone.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.3
    ramp.color_ramp.elements[0].color = (*[c * 0.78 for c in LOOK["sand"]], 1)
    ramp.color_ramp.elements[1].position = 0.7
    ramp.color_ramp.elements[1].color = (*[c * 1.18 for c in LOOK["sand"]], 1)
    link(tone.outputs["Fac"], ramp.inputs["Fac"])
    bsdf = n.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.88
    bsdf.inputs["Specular IOR Level"].default_value = 0.15
    link(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    # wind ripples as bump detail, strongest near the camera
    rot = n.new("ShaderNodeMapping")
    rot.inputs["Rotation"].default_value = (0, 0, 0.7)
    link(geo.outputs["Position"], rot.inputs["Vector"])
    wave = n.new("ShaderNodeTexWave")
    wave.inputs["Scale"].default_value = 0.42
    wave.inputs["Distortion"].default_value = 9.0
    wave.inputs["Detail"].default_value = 3
    wave.inputs["Detail Scale"].default_value = 1.6
    link(rot.outputs[0], wave.inputs["Vector"])
    grain = n.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 7.0
    link(geo.outputs["Position"], grain.inputs["Vector"])
    bump = n.new("ShaderNodeBump")
    view = n.new("ShaderNodeCameraData")
    near = math_node(n, link, "SUBTRACT", 1.0, math_node(n, link, "DIVIDE", view.outputs["View Distance"], 150.0))
    link(math_node(n, link, "MULTIPLY", math_node(n, link, "MAXIMUM", near, 0.12),
                   math_node(n, link, "MULTIPLY", tone.outputs["Fac"], 0.75)), bump.inputs["Strength"])
    bump.inputs["Distance"].default_value = 0.22
    link(math_node(n, link, "ADD", wave.outputs["Fac"], math_node(n, link, "MULTIPLY", grain.outputs["Fac"], 0.35)),
         bump.inputs["Height"])
    link(bump.outputs[0], bsdf.inputs["Normal"])
    hazed(n, link, bsdf.outputs[0], LOOK["haze"], LOOK["k"])
    return m


def grid_material():
    m, n, link = new_material("grid")
    geo = n.new("ShaderNodeNewGeometry")
    sep = n.new("ShaderNodeSeparateXYZ")
    link(geo.outputs["Position"], sep.inputs[0])
    cam = n.new("ShaderNodeCameraData")
    width = math_node(n, link, "ADD", 0.018, math_node(n, link, "MULTIPLY", cam.outputs["View Distance"], 0.00022))

    def line(axis):
        f = math_node(n, link, "FRACT", math_node(n, link, "MULTIPLY", axis, 0.38))
        d = math_node(n, link, "MINIMUM", f, math_node(n, link, "SUBTRACT", 1.0, f))
        return math_node(n, link, "LESS_THAN", d, width)

    mask = math_node(n, link, "MAXIMUM", line(sep.outputs["X"]), line(sep.outputs["Y"]))
    glow = n.new("ShaderNodeEmission")
    glow.inputs["Color"].default_value = (1.0, 0.56, 0.20, 1)
    lift = math_node(n, link, "ADD", 0.25, math_node(n, link, "MULTIPLY", sep.outputs["Z"], 0.10))
    link(math_node(n, link, "MULTIPLY", mask, math_node(n, link, "MULTIPLY", lift, 0.8)), glow.inputs["Strength"])
    base = n.new("ShaderNodeBsdfPrincipled")
    base.inputs["Base Color"].default_value = (*LOOK["sand"], 1)
    base.inputs["Roughness"].default_value = 0.9
    add = n.new("ShaderNodeAddShader")
    link(base.outputs[0], add.inputs[0])
    link(glow.outputs[0], add.inputs[1])
    hazed(n, link, add.outputs[0], LOOK["haze"], LOOK["k"])
    return m


# ---------- terrain mesh ----------
verts = np.stack([gx, gy, zs], -1).reshape(-1, 3)
idx = np.arange(NX * NY).reshape(NY, NX)
faces = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
mesh = bpy.data.meshes.new("dunes")
mesh.from_pydata(verts.tolist(), [], faces.tolist())
mesh.materials.append(grid_material() if SHOT == "grid" else sand_material())
mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), dtype=bool))
scene.collection.objects.link(bpy.data.objects.new("dunes", mesh))


def ground(x, y):
    return float(height(np.float64(x), np.float64(y)))


# ---------- camel caravan ----------
# Photographic cutouts (sprites/camel-*.png, transparent background, hooves on the bottom
# edge) standing upright on the crest. Modelled-from-primitives camels read as toys.
SPRITES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sprites")


def camel_card(path):
    """A unit-height plane textured with one cutout, origin between the hooves."""
    img = bpy.data.images.load(path)
    half = img.size[0] / img.size[1] / 2
    me = bpy.data.meshes.new(os.path.basename(path))
    me.from_pydata([(-half, 0, 0), (half, 0, 0), (half, 0, 1), (-half, 0, 1)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = c
    mat, n, link = new_material(me.name)
    tex = n.new("ShaderNodeTexImage")
    tex.image, tex.extension = img, "CLIP"
    tint = n.new("ShaderNodeVectorMath")
    tint.operation = "MULTIPLY"
    link(tex.outputs["Color"], tint.inputs[0])
    tint.inputs[1].default_value = (0.05, 0.08, 0.17) if SHOT == "night" else (0.68, 0.6, 0.54)
    lit = n.new("ShaderNodeEmission")
    link(tint.outputs[0], lit.inputs["Color"])
    clear = n.new("ShaderNodeBsdfTransparent")
    mix = n.new("ShaderNodeMixShader")
    link(tex.outputs["Alpha"], mix.inputs["Fac"])
    link(clear.outputs[0], mix.inputs[1])
    # haze only the opaque part, so the card edges stay invisible
    h = LOOK["haze"]
    dist = n.new("ShaderNodeCameraData").outputs["View Distance"]
    fade = math_node(n, link, "SUBTRACT", 1.0, math_node(
        n, link, "POWER", 2.718, math_node(n, link, "MULTIPLY", dist, -LOOK["k"] * .7)))
    air = n.new("ShaderNodeEmission")
    air.inputs["Color"].default_value = (*h, 1)
    foggy = n.new("ShaderNodeMixShader")
    link(fade, foggy.inputs["Fac"])
    link(lit.outputs[0], foggy.inputs[1])
    link(air.outputs[0], foggy.inputs[2])
    link(foggy.outputs[0], mix.inputs[2])
    out = n.new("ShaderNodeOutputMaterial")
    link(mix.outputs[0], out.inputs["Surface"])
    me.materials.append(mat)
    return me


CARAVAN_X = -19


def footing(x, y):
    return sum(ground(x + dx, y) for dx in (-1.1, 0, 1.1)) / 3 - 0.12


if SHOT != "grid":
    cards = [camel_card(os.path.join(SPRITES, "camel-%d.png" % i)) for i in (1, 2, 3, 4)]
    for i, kind in enumerate((3, 0, 1, 2, 1)):
        x = CARAVAN_X + i * 6.0
        y = float(caravan_y(x))
        o = bpy.data.objects.new("c", cards[kind])
        s = (4.4 if kind in (0, 2) else 4.0) * (1 + random.uniform(-.06, .06))   # riders stand taller
        o.scale = (s, s, s)
        scene.collection.objects.link(o)
        for f in (1, args.frames):
            nx = x + (0 if f == 1 else 5.0)
            o.location = (nx, float(caravan_y(nx)), footing(nx, float(caravan_y(nx))))
            o.keyframe_insert("location", frame=f)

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
(p0, c0), (p1, c1) = LOOK["sky"][0], LOOK["sky"][1]
els[0].position, els[0].color = p0, (*c0, 1)
els[1].position, els[1].color = p1, (*c1, 1)
for p, c in LOOK["sky"][2:]:
    els.new(p).color = (*c, 1)
link(sep.outputs["Z"], ramp.inputs["Fac"])
color = ramp.outputs["Color"]


def add_color(a, b):
    node = n.new("ShaderNodeVectorMath")
    node.operation = "ADD"
    link(a, node.inputs[0])
    link(b, node.inputs[1])
    return node.outputs[0]


def scaled(vec, fac):
    node = n.new("ShaderNodeVectorMath")
    node.operation = "SCALE"
    if isinstance(vec, tuple):
        node.inputs[0].default_value = vec
    else:
        link(vec, node.inputs[0])
    link(fac, node.inputs["Scale"])
    return node.outputs[0]


SUN_DIR = Vector((-0.50, 0.86, 0.085)).normalized()
if SHOT == "dawn":
    dot = n.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    link(tc.outputs["Generated"], dot.inputs[0])
    dot.inputs[1].default_value = SUN_DIR
    glow = math_node(n, link, "POWER", math_node(n, link, "MAXIMUM", dot.outputs["Value"], 0.0), 90.0)
    disc = math_node(n, link, "GREATER_THAN", dot.outputs["Value"], 0.99984)
    color = add_color(color, scaled((0.75, 0.34, 0.10), glow))
    halo = math_node(n, link, "POWER", math_node(n, link, "MAXIMUM", dot.outputs["Value"], 0.0), 2200.0)
    color = add_color(color, scaled((1.5, 0.85, 0.36), halo))
    color = add_color(color, scaled((2.6, 1.8, 0.95), disc))
if SHOT in ("night", "dawn"):
    # thin streaked cloud, so the sky is not a flat gradient
    stretch = n.new("ShaderNodeMapping")
    stretch.inputs["Scale"].default_value = (1.2, 1.2, 9.0)
    link(tc.outputs["Generated"], stretch.inputs["Vector"])
    cloud = n.new("ShaderNodeTexNoise")
    cloud.inputs["Scale"].default_value = 2.2
    cloud.inputs["Detail"].default_value = 9
    cloud.inputs["Roughness"].default_value = 0.65
    link(stretch.outputs[0], cloud.inputs["Vector"])
    shade = n.new("ShaderNodeMapRange")
    shade.inputs["From Min"].default_value = 0.38
    shade.inputs["From Max"].default_value = 0.68
    shade.inputs["To Min"].default_value = 0.72
    shade.inputs["To Max"].default_value = 1.38
    link(cloud.outputs["Fac"], shade.inputs["Value"])
    color = scaled(color, shade.outputs[0])
if SHOT in ("night", "grid"):
    vor = n.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 260
    link(tc.outputs["Generated"], vor.inputs["Vector"])
    star = math_node(n, link, "LESS_THAN", vor.outputs["Distance"], 0.09 if SHOT == "night" else 0.06)
    pick = n.new("ShaderNodeSeparateXYZ")
    link(vor.outputs["Color"], pick.inputs[0])
    star = math_node(n, link, "MULTIPLY", star, math_node(n, link, "POWER", pick.outputs["X"], 5.0))
    star = math_node(n, link, "MULTIPLY", star, math_node(n, link, "GREATER_THAN", sep.outputs["Z"], 0.02))
    color = add_color(color, scaled((1.6, 1.7, 2.1), star))
bg = n.new("ShaderNodeBackground")
link(color, bg.inputs["Color"])
out = n.new("ShaderNodeOutputWorld")
link(bg.outputs[0], out.inputs["Surface"])

# ---------- light ----------
sun = bpy.data.lights.new("sun", "SUN")
sun.energy, sun.color, direction = {
    "dawn": (5.2, (1.0, 0.58, 0.27), Vector((-0.93, 0.30, 0.20))),
    "night": (1.7, (0.42, 0.55, 1.0), Vector((-0.75, -0.30, 0.45))),
    "grid": (0.4, (0.55, 0.45, 1.0), Vector((-0.7, 0.2, 0.4))),
}[SHOT]
sun.angle = math.radians(1.2)
so = bpy.data.objects.new("sun", sun)
so.rotation_euler = direction.normalized().to_track_quat("Z", "Y").to_euler()
scene.collection.objects.link(so)

# ---------- camera ----------
cam = bpy.data.cameras.new("cam")
cam.lens = 30
cam.clip_end = 6000
co = bpy.data.objects.new("cam", cam)
scene.collection.objects.link(co)
scene.camera = co
aim = bpy.data.objects.new("aim", None)
scene.collection.objects.link(aim)
con = co.constraints.new("TRACK_TO")
con.target = aim
con.track_axis, con.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
scene.frame_start, scene.frame_end = 1, args.frames


def clear_height(x, y):
    return max(ground(x + dx, y + dy) for dx in (-6, 0, 6) for dy in (-4, 0, 8, 16))


for f in range(1, args.frames + 1):
    t = (f - 1) / max(1, args.frames - 1)
    e = t * t * (3 - 2 * t) * 0.5 + t * 0.5
    if SHOT == "dawn":        # glide forward and sink toward the caravan
        pos = Vector((6 - 8 * e, -6 + 38 * e, 0))
        pos.z = max(clear_height(0, 6) + 13 - 6 * e, clear_height(pos.x, pos.y) + 4)
        look = Vector((-2, 100, 23 - 2 * e))
    elif SHOT == "night":     # hold low and tilt up into the sky
        pos = Vector((2, 6 + 8 * e, 0))
        pos.z = clear_height(2, 10) + 7
        look = Vector((6, 110, pos.z + 6 + 17 * e))
    else:                     # long forward drift over the mesh
        pos = Vector((0, -10 + 55 * e, 0))
        pos.z = clear_height(0, 16) + 15 - 3 * e
        look = Vector((0, 130, 14))
    co.location, aim.location = pos, look
    co.keyframe_insert("location", frame=f)
    aim.keyframe_insert("location", frame=f)

# ---------- star trails: arcs around a pole, drawn longer as the shot plays ----------
if SHOT == "night":
    pole = Vector((0.30, 0.88, 0.37)).normalized()
    u = pole.orthogonal().normalized()
    v = pole.cross(u)
    for group, (strength, tint, radius) in enumerate(
            ((0.35, (0.55, 0.68, 1.0), 0.20), (0.8, (0.85, 0.88, 1.0), 0.28), (1.7, (1.0, 0.86, 0.66), 0.40))):
        curve = bpy.data.curves.new("trails%d" % group, "CURVE")
        curve.dimensions = "3D"
        curve.bevel_depth = radius
        curve.bevel_resolution = 1
        for _ in range((520, 230, 60)[group]):
            r = 0.02 + random.random() ** 0.75 * 0.95
            a0 = random.uniform(0, 2 * math.pi)
            sweep = random.uniform(0.35, 0.75)
            sp = curve.splines.new("POLY")
            sp.points.add(23)
            for i, p in enumerate(sp.points):
                a = a0 + sweep * i / 23
                d = (pole * math.cos(r) + (u * math.cos(a) + v * math.sin(a)) * math.sin(r)) * 900
                p.co = (d.x, d.y, d.z, 1)
        mat, nn, ln = new_material("star%d" % group)
        em = nn.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (*tint, 1)
        em.inputs["Strength"].default_value = strength
        mo = nn.new("ShaderNodeOutputMaterial")
        ln(em.outputs[0], mo.inputs["Surface"])
        curve.materials.append(mat)
        ob = bpy.data.objects.new(curve.name, curve)
        ob.visible_shadow = False
        ob.visible_diffuse = False
        scene.collection.objects.link(ob)
        curve.bevel_factor_end = 0.03
        curve.keyframe_insert("bevel_factor_end", frame=1)
        curve.bevel_factor_end = 1.0
        curve.keyframe_insert("bevel_factor_end", frame=args.frames)

# ---------- render ----------
r = scene.render
r.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
for kind in ("OPTIX", "CUDA", "HIP", "METAL"):
    try:
        prefs.compute_device_type = kind
    except TypeError:
        continue
    prefs.get_devices()
    if any(d.type == kind for d in prefs.devices):
        for d in prefs.devices:
            d.use = d.type == kind
        scene.cycles.device = "GPU"
        break
scene.cycles.samples = 48
scene.cycles.use_denoising = SHOT == "dawn"   # denoising erases pin-point stars and fine grid lines
scene.cycles.max_bounces = 4
r.use_persistent_data = True
r.resolution_x, r.resolution_y = args.width, args.width * 9 // 16
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
r.image_settings.file_format = "PNG"
if args.still:
    scene.frame_set(args.still)
    r.filepath = f"{args.out}/still_{SHOT}_{args.still:04d}.png"
    bpy.ops.render.render(write_still=True)
else:
    r.filepath = f"{args.out}/"
    bpy.ops.render.render(animation=True)
