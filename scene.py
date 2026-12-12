"""Blender side of the power-up kit: stands a painted card on real ground and lights it the way the kit does.

  blender -b -y --factory-startup -P scene.py -- --card out/ss1_blast.png --out dbg/still.png --pct 40 --samples 8

  blender ... -- --card seq --frames 1-96 --out dbg/seq/card_####.png

One key sun (the only shadow), a weak fill with no shadow, the Poly Haven puresky for sky light (its own sun clamped
out of the lighting), dry_ground_01 through props_lib.tex_mat, eye-level camera, Cycles CPU, OIDN, AgX Medium High
Contrast. The card is a plane whose rotation IS the camera's: always flat to camera, the kit's first rule.
"""
import bpy, math, os, sys, argparse
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kitlight as K
import props_lib as P

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--card", required=True, help="a png, or a folder of card_####.png frames")
ap.add_argument("--out", required=True)
ap.add_argument("--pct", type=float, default=40)
ap.add_argument("--samples", type=int, default=8)
ap.add_argument("--frames", default="", help="a-b for a sequence render")
ap.add_argument("--fps", type=int, default=24)
ap.add_argument("--glow", default="", help="optional glow png/folder: emissive aura plane behind the card")
ap.add_argument("--nocard", action="store_true", help="render the set only (a plate to composite cards over)")
ap.add_argument("--noshadow", action="store_true", help="skip the painted contact shadow (debug)")
ap.add_argument("--height", type=float, default=2.55, help="card height in metres")
ap.add_argument("--cam-y", type=float, default=-9.0)
ap.add_argument("--push", type=float, default=1.4, help="metres the camera creeps in over a sequence")
ap.add_argument("--lens", type=float, default=85.0)
ap.add_argument("--emission", type=float, default=0.8)
ap.add_argument("--roll", type=float, default=0.0, help="degrees the card is rolled in its own plane")
ap.add_argument("--lift", type=float, default=0.0,
                help="metres the card floats above the ground (a flying shot); the camera rises 0.85x with it so the "
                     "hair stays in frame, and the contact shadow below shrinks and fades with height")
ap.add_argument("--key", type=float, default=1.75, help="the one shadow-casting sun; 0 leaves only sky light")
ap.add_argument("--silhouette", action="store_true",
                help="multiply the card's colour down to a dark shape: the opening shot, back-lit")
ap.add_argument("--card-offset", type=int, default=0,
                help="scene frame N reads card N+offset; only needed when the card files are numbered from 1 but "
                     "the render runs on absolute frames")
ap.add_argument("--exposure", type=float, default=0.0)
a = ap.parse_args(A)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
K.render_settings(samples=a.samples, w=1080, h=1920, pct=int(a.pct))
sc.view_settings.exposure = a.exposure
sc.render.fps = a.fps

# ---- bloom is post, in assemble.py: Blender 5.3 moved the compositor to a node group and it is not worth the
#      API risk mid-shot; a numpy glare pass over the rendered frames does the same job and can be re-run free ----

# ---- sky: puresky, the picture's sun clamped out of the lighting ----
K.sky("kloofendal_48d_partly_cloudy_puresky_4k.hdr", strength=0.62, sun_az=142)

# ---- ground: dry_ground_01 through the kit's own textured material ----
bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, 0))
ground = bpy.context.object
gm = P.tex_mat("power_ground", "dry_ground_01", "#a08a63", contrast=0.95, size=4.5, proj="BOX", rough=0.92,
               bump=0.35, use_var=False)   # a fresh plane has no 'var' colour, and UV would stretch one tile over 80 m
ground.data.materials.append(gm)

# ---- one key sun that casts the only shadows, one fill that casts none ----
K.sun(200, 34, a.key, color="#ffeacb", angle=2.5, name="key")
K.sun(20, 26, 0.8, color="#bcd4ff", angle=70, name="fill", shadow=False)

# ---- camera: eye level, straight on, 50 mm, vertical ----
bpy.ops.object.camera_add(location=(0, a.cam_y, 1.05 + 0.85 * a.lift))
cam = bpy.context.object
cam.data.lens = a.lens
cam.data.sensor_fit = "VERTICAL"
cam.data.sensor_height = 24
cam.data.dof.use_dof = True
cam.data.dof.focus_distance = abs(a.cam_y)
cam.data.dof.aperture_fstop = 5.6
cam.data.dof.aperture_blades = 7
sc.camera = cam
TILT = math.radians(0.0)
cam.rotation_mode = "XYZ"
cam.rotation_euler = (math.pi / 2 + TILT, 0, 0)
bpy.context.view_layer.update()

# ---- a slow push in over the shot: the camera moves, the card never turns ----
def _all_fcurves(action):
    """Blender 5.x moved keyframes into action layers/channelbags; `action.fcurves` only exists on legacy actions."""
    if action is None:
        return []
    try:
        return list(action.fcurves)
    except AttributeError:
        pass
    out = []
    for layer in getattr(action, "layers", []):
        for strip in getattr(layer, "strips", []):
            for cb in getattr(strip, "channelbags", []):
                out.extend(cb.fcurves)
    return out


if a.frames and a.push:
    b0, b1 = (int(v) for v in a.frames.split("-"))
    cam.location.y = a.cam_y
    cam.keyframe_insert("location", index=1, frame=b0)
    cam.location.y = a.cam_y + a.push
    cam.keyframe_insert("location", index=1, frame=b1)
    f0 = abs(a.cam_y)
    cam.data.dof.focus_distance = f0
    cam.data.dof.keyframe_insert("focus_distance", frame=b0)
    cam.data.dof.focus_distance = abs(a.cam_y + a.push)
    cam.data.dof.keyframe_insert("focus_distance", frame=b1)
    for fc in _all_fcurves(cam.animation_data.action if cam.animation_data else None):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    cam.location.y = a.cam_y

# ---- the card: a plane in its own XY with the camera's own rotation (flat to camera) ----
CARD_H = a.height
CARD_W = CARD_H * 4.0 / 7.4
FOOT_SINK = 0.75 * (CARD_H / 7.4)      # the painted feet sit 0.75 head units above the canvas bottom


def card_plane(path, name, behind=False, emis=None):
    z0 = CARD_H / 2 - FOOT_SINK + a.lift
    off = Vector((0, 0, 0))
    if behind:                      # push the glow plane away from the camera: coplanar cards fight and the glow wins
        off = (cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))) * 0.03
    bpy.ops.mesh.primitive_plane_add(size=1, location=Vector((0, 0, z0)) + off)
    o = bpy.context.object
    o.name = name
    o.scale = (CARD_W, CARD_H, 1)
    o.rotation_mode = "XYZ"
    o.rotation_euler = cam.rotation_euler.copy()   # never a constraint: copy the euler the camera really uses
    if a.roll:                                     # spin the card in its own plane — that is how a card flies
        from mathutils import Quaternion
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = cam.matrix_world.to_quaternion() @ Quaternion((0, 0, 1), math.radians(a.roll))
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.blend_method = "BLEND"
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    if os.path.isdir(path):
        files = sorted(f for f in os.listdir(path) if f.lower().endswith(".png"))
        img = bpy.data.images.load(os.path.join(path, files[0]))   # 5.3 refuses to "load" a directory
        img.source = "SEQUENCE"
        print("SEQUENCE", len(files), "frames from", files[0])
    else:
        img = bpy.data.images.load(path)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "CLIP"
    tex.interpolation = "Linear"
    color_out = tex.outputs["Color"]
    if a.silhouette:
        # a card is lit from the front, so "back-lit" means: take its own colour away and leave a shape against the
        # sky. Mixing toward near-black (rather than multiplying) keeps the shape neutral instead of a dark red gi.
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MIX"
        mix.inputs[0].default_value = 0.985
        mix.inputs[7].default_value = (0.015, 0.015, 0.02, 1.0)
        nt.links.new(tex.outputs["Color"], mix.inputs[6])
        color_out = mix.outputs[2]
    if a.card_offset:
        tex.image_user.frame_offset = a.card_offset
        tex.image_user.frame_duration = 100000
        tex.image_user.frame_start = 0
        tex.image_user.use_cyclic = False
        print("CARD OFFSET", a.card_offset, "-> scene frame N reads card", a.card_offset, "+ N")
    nt.links.new(color_out, bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(color_out, bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = a.emission if emis is None else emis
    bsdf.inputs["Roughness"].default_value = 0.85
    bsdf.inputs["Specular IOR Level"].default_value = 0.08
    o.data.materials.append(m)
    o.visible_shadow = False          # a sheet's shadow is a bar across the field — the blob decal does that job
    return o


card_plane(a.card, "card")
if a.glow:
    card_plane(a.glow, "glow", behind=True, emis=1.5)


def contact_shadow(rx=0.78, ry=0.44, opacity_=0.55):
    """a card is a paper cutout: a real sun throws the shadow of a sheet, not of a body. So the cards stop casting
    (visible_shadow off) and the contact is painted the way 2D does it: one soft dark blob under the feet."""
    import numpy as np
    n = 128
    yy, xx = np.mgrid[0:n, 0:n]
    r = np.hypot((xx - n / 2) / (n / 2), (yy - n / 2) / (n / 2))
    a = np.clip(1.0 - r, 0.0, 1.0) ** 1.7 * opacity_
    px = np.ones((n, n, 4), np.float32)
    px[..., :3] = 0.02
    px[..., 3] = a
    img = bpy.data.images.new("contact_blob", n, n, alpha=True)
    img.pixels.foreach_set(px.ravel())
    img.pack()

    bpy.ops.mesh.primitive_plane_add(size=2, location=(0.10, 0.06, 0.004))
    o = bpy.context.object
    o.name = "contact"
    o.scale = (rx, ry, 1)
    m = bpy.data.materials.new("contact")
    m.use_nodes = True
    m.blend_method = "BLEND"
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "CLIP"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    o.data.materials.append(m)
    return o


if not a.nocard and not a.noshadow:
    # the blob is the character's shadow on the ground: from height it spreads out and fades
    k = 1.0 / (1.0 + 0.45 * a.lift)
    contact_shadow(rx=0.78 / k, ry=0.44 / k, opacity_=0.55 * k)

# ---- render ----
out_abs = os.path.abspath(a.out)
os.makedirs(os.path.dirname(out_abs), exist_ok=True)
if a.frames:
    b0, b1 = (int(v) for v in a.frames.split("-"))
    sc.frame_start, sc.frame_end = b0, b1
    sc.render.filepath = out_abs
    bpy.ops.render.render(animation=True)
else:
    sc.render.filepath = out_abs
    bpy.ops.render.render(write_still=True)
print("RENDERED", out_abs)
