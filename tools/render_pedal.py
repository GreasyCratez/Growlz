"""Optional art bake: blender -b -P tools/render_pedal.py [-- --draft] [-- --desk] [-- --dry]
(Blender 5.x), after python tools/face_paint.py and python tools/desk_wood.py.

The normal MPC build uses this script's checked-in results in tools/chassis/: pedal.png (the plate, 1280 x 628, RGBA on a transparent
film with the pedal's own shadow), desk.png (--desk: the butcher-block desk alone under the same lights),
anchors.json (where every live control sits on the screen) . All geometry, materials and lighting are original. Positions are in inches (face_geom.py).
Same route as Junkz 0.2.0 and Howlz 0.2.0 (handbook references/pedal-3d-process.md).
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import face_geom as G  # noqa: E402

DRAFT = "--draft" in sys.argv
DESK = "--desk" in sys.argv          # the desk alone (desk.png)
DRY = "--dry" in sys.argv            # print the framing, render nothing
OUT = TOOLS / "chassis"
OUT.mkdir(exist_ok=True)
SW, SH = 1280, 628
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 24 if DRAFT else 220
scene.cycles.use_denoising = True
prefs = bpy.context.preferences.addons["cycles"].preferences
for backend in ("OPTIX", "CUDA", "HIP", "METAL"):
    try:
        prefs.compute_device_type = backend
        prefs.refresh_devices()
        if any(dev.type == backend for dev in prefs.devices):
            for dev in prefs.devices:
                dev.use = dev.type == backend
            scene.cycles.device = "GPU"
            break
    except (TypeError, RuntimeError):
        continue
scene.render.resolution_x, scene.render.resolution_y = SW, SH
scene.render.resolution_percentage = 100
scene.render.film_transparent = not DESK
scene.render.image_settings.color_mode = "RGB" if DESK else "RGBA"
scene.world = bpy.data.worlds.new("Dim studio")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.17, 0.17, 0.18, 1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.30
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"


def material(name, color, metal=0.0, rough=0.4, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    if coat:
        p.inputs["Coat Weight"].default_value = coat
        p.inputs["Coat Roughness"].default_value = 0.08
    return m


def srgb(c):
    return tuple(((v / 255.0) / 12.92) if v / 255.0 <= 0.04045 else (((v / 255.0) + 0.055) / 1.055) ** 2.4 for v in c)


ALU = srgb((192, 194, 196))
chrome = material("Chrome", (0.86, 0.86, 0.86), 1.0, 0.08)
nickel = material("Satin nickel", (0.62, 0.62, 0.61), 1.0, 0.30)
black = material("Satin black knob", (0.012, 0.012, 0.013), 0.0, 0.32, 0.25)
screwm = material("Black oxide screw", (0.05, 0.05, 0.055), 0.8, 0.35)
rubber = material("Black plastic", (0.012, 0.012, 0.012), 0.0, 0.5)
led_red = material("LED lens", srgb((120, 8, 10)), 0.0, 0.10, 0.9)

# the top: the print on speckled black enamel. The yellow ink and the black ground share one satin paint; the walls
# are the same black without the print.
enamel = material("Black enamel", srgb((28, 28, 27)), 0.0, 0.46, 0.15)
nt = enamel.node_tree
bsdf = nt.nodes["Principled BSDF"]
tc = nt.nodes.new("ShaderNodeTexCoord")
mp = nt.nodes.new("ShaderNodeMapping")
mp.inputs["Location"].default_value = (0.5, 0.5, 0)
mp.inputs["Scale"].default_value = (1.0 / G.PED_W, 1.0 / G.PED_L, 1)
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = bpy.data.images.load(str(OUT / "face.png"))
tex.extension = "EXTEND"
tex.interpolation = "Cubic"
geo = nt.nodes.new("ShaderNodeNewGeometry")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
top = nt.nodes.new("ShaderNodeMapRange")
top.inputs["From Min"].default_value = 0.55
top.inputs["From Max"].default_value = 0.90
mixc = nt.nodes.new("ShaderNodeMix")
mixc.data_type = "RGBA"
mixc.inputs["A"].default_value = (*srgb((24, 24, 23)), 1)
nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
nt.links.new(geo.outputs["Normal"], sep.inputs["Vector"])
nt.links.new(sep.outputs["Z"], top.inputs["Value"])
nt.links.new(top.outputs["Result"], mixc.inputs["Factor"])
nt.links.new(tex.outputs["Color"], mixc.inputs["B"])
nt.links.new(mixc.outputs["Result"], bsdf.inputs["Base Color"])
# the speckle also roughens the paint a little, so it is not mirror-smooth
rough = nt.nodes.new("ShaderNodeMapRange")
rough.inputs["From Min"].default_value = 0.0
rough.inputs["From Max"].default_value = 0.4
rough.inputs["To Min"].default_value = 0.62
rough.inputs["To Max"].default_value = 0.40
bw = nt.nodes.new("ShaderNodeRGBToBW")
nt.links.new(tex.outputs["Color"], bw.inputs["Color"])
nt.links.new(bw.outputs["Val"], rough.inputs["Value"])
nt.links.new(rough.outputs["Result"], bsdf.inputs["Roughness"])


def finish(obj, name, mat, bevel=0.0, segments=4):
    obj.name = name
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("Rolled edge", "BEVEL")
        mod.width = bevel
        mod.segments = segments
        normal = obj.modifiers.new("Machined normals", "WEIGHTED_NORMAL")
        normal.keep_sharp = True
    return obj


def box(name, loc, dims, mat, bevel=0.035, segments=4):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, name, mat, bevel, segments)


def cyl(name, loc, r, h, mat, rot=(0, 0, 0), bevel=0.012, n=96):
    bpy.ops.mesh.primitive_cylinder_add(vertices=n, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.object
    for f in o.data.polygons:
        f.use_smooth = len(f.vertices) == 4
    return finish(o, name, mat, bevel)


def lathe(name, x, y, z0, profile, mat, knurl=0, depth=0.0, seg=240):
    """A turned part from (z, r, knurl weight) rings; knurl > 0 cuts that many fine ribs where the weight is 1."""
    bm = bmesh.new()
    loops = []
    for zf, rf, kw in profile:
        loop = []
        for i in range(seg):
            a = i * math.tau / seg
            rib = 1.0 - depth * kw * (0.5 - 0.5 * math.cos(knurl * a)) if knurl else 1.0
            r = rf * rib
            loop.append(bm.verts.new((r * math.cos(a), r * math.sin(a), zf)))
        loops.append(loop)
    for la, lb in zip(loops, loops[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((la[i], la[j], lb[j], lb[i]))
    cap = bm.verts.new((0, 0, profile[-1][0]))
    for i in range(seg):
        bm.faces.new((loops[-1][i], loops[-1][(i + 1) % seg], cap))
    bm.faces.new(list(reversed(loops[0])))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for f in me.polygons:
        f.use_smooth = True
    o = bpy.data.objects.new(name, me)
    o.location = (x, y, z0)
    scene.collection.objects.link(o)
    me.materials.append(mat)
    return o


def knob_profile(R, h):
    """The bass driver's knob: a knurled flared skirt, a short shoulder, a flat top with a soft chamfer."""
    return [(0.00, 0.97 * R, 1.0), (0.02 * h, R, 1.0), (0.58 * h, 0.90 * R, 1.0), (0.70 * h, 0.86 * R, 0.5), (0.90 * h, 0.86 * R, 0.0),
            (0.96 * h, 0.82 * R, 0.0), (0.99 * h, 0.76 * R, 0.0), (h, 0.70 * R, 0.0), (h, 0.0001, 0.0)]


H = G.PED_H
# the desk: an oiled butcher-block top (tools/desk_wood.py draws the colour and the relief, 192 px per inch).
# Under the pedal it is the shadow catcher, so the plate carries the pedal's real shadow and the wood's warm bounce;
# with --desk it is rendered by itself, as the page background.
TABLE_W, TABLE_H, TABLE_CX = 18.0, 10.0, 2.05
wood = bpy.data.materials.new("Butcher block")
wood.use_nodes = True
wn = wood.node_tree
wb = wn.nodes["Principled BSDF"]
wtc = wn.nodes.new("ShaderNodeTexCoord")
wmp = wn.nodes.new("ShaderNodeMapping")
wmp.inputs["Location"].default_value = (0.5 - TABLE_CX / TABLE_W, 0.5, 0)
wmp.inputs["Scale"].default_value = (1.0 / TABLE_W, 1.0 / TABLE_H, 1)
wcol = wn.nodes.new("ShaderNodeTexImage")
wcol.image = bpy.data.images.load(str(OUT / "desk_albedo.png"))
wcol.interpolation = "Cubic"
whgt = wn.nodes.new("ShaderNodeTexImage")
whgt.image = bpy.data.images.load(str(OUT / "desk_height.png"))
whgt.image.colorspace_settings.name = "Non-Color"
wbump = wn.nodes.new("ShaderNodeBump")
wbump.inputs["Strength"].default_value = 0.22
wbump.inputs["Distance"].default_value = 0.012
wrough = wn.nodes.new("ShaderNodeMapRange")       # pores and seams stay matt, the sanded wood takes the oil
wrough.inputs["To Min"].default_value = 0.68
wrough.inputs["To Max"].default_value = 0.50
wn.links.new(wtc.outputs["Object"], wmp.inputs["Vector"])
wn.links.new(wmp.outputs["Vector"], wcol.inputs["Vector"])
wn.links.new(wmp.outputs["Vector"], whgt.inputs["Vector"])
wn.links.new(wcol.outputs["Color"], wb.inputs["Base Color"])
wn.links.new(whgt.outputs["Color"], wbump.inputs["Height"])
wn.links.new(wbump.outputs["Normal"], wb.inputs["Normal"])
wn.links.new(whgt.outputs["Color"], wrough.inputs["Value"])
wn.links.new(wrough.outputs["Result"], wb.inputs["Roughness"])
wb.inputs["Coat Weight"].default_value = 0.10
wb.inputs["Coat Roughness"].default_value = 0.34

bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, 0))
catcher = bpy.context.object
catcher.name = "Desk"
catcher.data.materials.append(wood)
catcher.is_shadow_catcher = not DESK
box("Die-cast box", (0, 0, H / 2), (G.PED_W, G.PED_L, H), enamel, 0.09, 12)
box("Base plate", (0, 0, 0.012), (G.PED_W - 0.03, G.PED_L - 0.03, 0.05), rubber, 0.01)

anchors = {"knobs": {}, "buttons": {}}
U = G.UNIT
R = G.KNOB_R * U
HK = 0.46
for name, (u, v) in G.KNOBS.items():
    x, y = G.model_xy(u, v)
    cyl("Pot nut", (x, y, H + 0.012), R * 0.70, 0.024, nickel, bevel=0.004, n=6)
    lathe(name + " knob", x, y, H + 0.03, knob_profile(R, HK), black, knurl=48, depth=0.04)
    anchors["knobs"][name] = dict(c=(x, y, H + 0.03 + HK), ex=(x + R, y, H + 0.03 + HK), ey=(x, y + R, H + 0.03 + HK),
                                  ez=(x, y, H + 0.03 + HK - R))

# push buttons: a black cap with a domed top in a bezel (the live ones get a lit ring from the skin)
BR = G.BTN_R * U
for name, (u, v) in G.BUTTONS.items():
    x, y = G.model_xy(u, v)
    cyl("Button bezel", (x, y, H + 0.012), BR * 1.22, 0.024, nickel, bevel=0.006)
    dome = [(0.0, BR, 0.0), (0.02, BR, 0.0), (0.085, BR, 0.0), (0.115, 0.93 * BR, 0.0), (0.135, 0.78 * BR, 0.0), (0.145, 0.50 * BR, 0.0),
            (0.150, 0.0001, 0.0)]
    lathe(name + " button", x, y, H + 0.024, dome, black)
    rr = (G.BTN_R + 6) * U
    anchors["buttons"][name] = dict(c=(x, y, H + 0.026), ex=(x + rr, y, H + 0.026), ey=(x, y + rr, H + 0.026))

# the lamp: a pink lens (unlit here; the skin lights it)
lx, ly = G.model_xy(*G.LED)
cyl("Lamp bezel", (lx, ly, H + 0.012), G.LED_R * U * 1.35, 0.024, nickel, bevel=0.006, n=48)
cyl("Lamp lens", (lx, ly, H + 0.034), G.LED_R * U, 0.06, led_red, bevel=0.02, n=48)
anchors["led"] = (lx, ly, H + 0.07)

# footswitch: washer, hex nut, threaded bushing, the plunger
fx, fy = G.model_xy(*G.FS)
cyl("Switch washer", (fx, fy, H + 0.010), 0.38, 0.020, nickel, bevel=0.004)
o = cyl("Switch nut", (fx, fy, H + 0.062), 0.355, 0.084, chrome, bevel=0.015, n=6)
o.rotation_euler = (0, 0, math.radians(21))
cyl("Switch bushing", (fx, fy, H + 0.15), 0.265, 0.12, chrome, bevel=0.013)
cyl("Switch plunger", (fx, fy, H + 0.29), 0.215, 0.22, chrome, bevel=0.044)

# corner screws: black oxide pan heads with a cross
for (u, v) in G.SCREWS:
    sx, sy = G.model_xy(u, v)
    cyl("Screw", (sx, sy, H + 0.018), 0.085, 0.036, screwm, bevel=0.016, n=48)
    for rot in (0, math.pi / 2):
        b = box("Screw slot", (sx, sy, H + 0.036), (0.11, 0.022, 0.02), rubber, 0.002)
        b.rotation_euler = (0, 0, rot + 0.5)

# jacks on the side walls
for name, (side, v) in G.JACKS.items():
    _, jy = G.model_xy(0, v)
    px = side * G.PED_W / 2
    jz = 0.74
    rot = (0, math.pi / 2, 0)
    cyl("Jack washer", (px + side * 0.008, jy, jz), 0.255, 0.016, rubber, rot, bevel=0.004)
    cyl("Jack nut", (px + side * 0.045, jy, jz), 0.225, 0.055, nickel, rot, bevel=0.012, n=6)
    cyl("Jack sleeve", (px + side * 0.105, jy, jz), 0.160, 0.075, nickel, rot, bevel=0.012)
    cyl("Jack bore", (px + side * 0.144, jy, jz), 0.105, 0.004, rubber, rot, bevel=0)


def area(name, loc, power, color, size, height, aim=(0, 0, 1.0)):
    bpy.ops.object.light_add(type="AREA", location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.rotation_euler = (Vector(aim) - ob.location).to_track_quat("-Z", "Y").to_euler()
    ob.data.energy = power
    ob.data.color = color
    ob.data.shape = "RECTANGLE"
    ob.data.size = size
    ob.data.size_y = height


area("Key softbox", (-7.5, 2.5, 11), 1500, (1.0, 0.97, 0.93), 8, 6)
area("Front fill", (1.5, -10, 7), 520, (1.0, 0.98, 0.96), 9, 3)
area("Right edge", (9, 1, 5), 560, (0.82, 0.90, 1.0), 4, 6)
area("Back strip", (0, 9, 6), 480, (1.0, 0.92, 0.82), 10, 1.2)
area("Overhead reflector", (0, 7.0, 21.0), 1100, (1.0, 1.0, 1.0), 18, 12, aim=(0, 0, 0))

# camera: in front of and above the pedal, the pedal framed on the left of the screen. Little tilt: the knobs stand
# 0.5 in tall and hide what is behind them, and the legends sit above each knob.
TILT = math.radians(12)
DIST = 18.1                           # the pedal at 95 %, wood round it (0.2.2)
target = Vector((0, -0.02, H * 0.60))
bpy.ops.object.camera_add(location=target + Vector((0, -math.sin(TILT) * DIST, math.cos(TILT) * DIST)))
cam = bpy.context.object
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.type = "PERSP"
cam.data.lens = 70
cam.data.shift_x = 0.2108
cam.data.shift_y = 0.0
scene.camera = cam
bpy.context.view_layer.update()


def pixel(pos):
    v = world_to_camera_view(scene, cam, Vector(pos))
    return [round(SW * v.x, 2), round(SH * (1 - v.y), 2)]


layout = {"knobs": {k: {n: pixel(p) for n, p in d.items()} for k, d in anchors["knobs"].items()},
          "buttons": {k: {n: pixel(p) for n, p in d.items()} for k, d in anchors["buttons"].items()}}
layout["led"] = pixel(anchors["led"])
layout["led_r"] = round(pixel((lx + G.LED_R * U, ly, H))[0] - pixel((lx, ly, H))[0], 2)
layout["footswitch"] = dict(c=pixel((fx, fy, H + 0.25)), top=pixel((fx, fy + 0.38, H + 0.40)), bottom=pixel((fx, fy - 0.39, H)),
                            left=pixel((fx - 0.42, fy, H + 0.1)), right=pixel((fx + 0.42, fy, H + 0.1)))
corners = [pixel((sx * G.PED_W / 2, sy * G.PED_L / 2, z)) for sx in (-1, 1) for sy in (-1, 1) for z in (0, H)]
layout["box"] = [min(c[0] for c in corners), min(c[1] for c in corners), max(c[0] for c in corners), max(c[1] for c in corners)]
print("BOX", layout["box"])
if DRY:
    sys.exit(0)
if DESK:
    for ob in scene.objects:
        if ob.type == "MESH" and ob is not catcher:
            ob.hide_render = True
    scene.render.filepath = str(OUT / ("desk_draft.png" if DRAFT else "desk.png"))
else:
    (OUT / "anchors.json").write_text(json.dumps(layout, indent=1) + "\n")
    scene.render.filepath = str(OUT / ("pedal_draft.png" if DRAFT else "pedal.png"))
bpy.ops.render.render(write_still=True)
print("box px", layout["box"])
