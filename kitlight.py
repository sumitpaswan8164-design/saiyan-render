"""The kit's lighting rules, lifted from stories/01-salted-cows/sets.py so this story lights its cards exactly like the
approved ones: one key sun that casts the only shadows, the HDRI sky (its own sun hotspot clipped out of the LIGHTING
but still visible to the camera), Cycles CPU, AgX Medium High Contrast, flicker-locked samples.
"""
import bpy, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
# assets live beside the kit (rick-match/assets) when this story sits inside the kit, and beside this file when the
# story is copied out on its own — as ci/build_repo.py does for the GitHub Actions render
A = next((p for p in (os.path.join(HERE, "assets"), os.path.join(ROOT, "assets")) if os.path.isdir(p)),
         os.path.join(ROOT, "assets"))


def lin(h, a=1.0):
    h = h.lstrip("#")
    return tuple(((int(h[i:i + 2], 16) / 255) ** 2.2) for i in (0, 2, 4)) + (a,)


def link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o)
    return o


def hdri_sun_az(img):
    """azimuth (deg) of the brightest pixel in the upper half of an equirect HDRI"""
    import numpy as np
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    lum = px[h // 2:, :, 0] + px[h // 2:, :, 1] + px[h // 2:, :, 2]
    j, i = np.unravel_index(np.argmax(lum), lum.shape)
    th = ((i + 0.5) / w - 0.5) * 2 * math.pi
    return math.degrees(math.pi - th)


SKY = {"az": None}


def sky(hdri, strength=1.0, rot=0.0, tint=None, sky_only=None, sun_az=None, sat=1.0, grad=None):
    """HDRI world; the picture's own sun is clamped out of the lighting so only the key lamp draws shadows"""
    sc = bpy.context.scene
    w = bpy.data.worlds.new("sky")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    N, L = nt.nodes, nt.links.new
    bg, out = N["Background"], N["World Output"]
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot))
    env = N.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(os.path.join(A, "dl_hdri", hdri), check_existing=True)
    if sun_az is not None:
        rot = hdri_sun_az(env.image) - sun_az
        mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot))
        print("sky rot", round(rot, 1))
    SKY["az"] = ((hdri_sun_az(env.image) + 180.0 - rot + 180.0) % 360.0) - 180.0
    print("sky sun really at az", round(SKY["az"], 1), flush=True)
    L(tc.outputs["Generated"], mp.inputs["Vector"])
    L(mp.outputs["Vector"], env.inputs["Vector"])
    col = env.outputs["Color"]
    if tint:
        mx = N.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.blend_type = "MULTIPLY"
        mx.inputs["Factor"].default_value = 1.0
        L(col, mx.inputs[6])
        mx.inputs[7].default_value = lin(tint)
        col = mx.outputs[2]
    clampn = N.new("ShaderNodeVectorMath")
    clampn.operation = "MINIMUM"
    L(col, clampn.inputs[0])
    clampn.inputs[1].default_value = (3.0, 3.0, 3.0)
    L(clampn.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    if sky_only:
        cs = col
        if sat != 1.0:
            hs = N.new("ShaderNodeHueSaturation")
            hs.inputs["Saturation"].default_value = sat
            L(col, hs.inputs["Color"])
            cs = hs.outputs["Color"]
        if grad:
            sx = N.new("ShaderNodeSeparateXYZ")
            L(tc.outputs["Generated"], sx.inputs[0])
            cr = N.new("ShaderNodeValToRGB")
            L(sx.outputs["Z"], cr.inputs[0])
            e = cr.color_ramp.elements
            e[0].position = 0.5
            e[0].color = lin(grad[0])
            e[1].position = 0.75
            e[1].color = lin(grad[2])
            ee = e.new(0.53)
            ee.color = lin(grad[1])
            mm = N.new("ShaderNodeMix")
            mm.data_type = "RGBA"
            mm.blend_type = "MULTIPLY"
            mm.inputs["Factor"].default_value = 1.0
            L(cs, mm.inputs[6])
            L(cr.outputs["Color"], mm.inputs[7])
            cs = mm.outputs[2]
        bg2 = N.new("ShaderNodeBackground")
        L(cs, bg2.inputs["Color"])
        bg.inputs["Strength"].default_value = sky_only[1]
        bg2.inputs["Strength"].default_value = sky_only[0]
        lp = N.new("ShaderNodeLightPath")
        ms = N.new("ShaderNodeMixShader")
        L(lp.outputs["Is Camera Ray"], ms.inputs[0])
        L(bg.outputs[0], ms.inputs[1])
        L(bg2.outputs[0], ms.inputs[2])
        L(ms.outputs[0], out.inputs["Surface"])
    else:
        bg2 = N.new("ShaderNodeBackground")
        L(col, bg2.inputs["Color"])
        bg2.inputs["Strength"].default_value = strength
        lp = N.new("ShaderNodeLightPath")
        ms = N.new("ShaderNodeMixShader")
        L(lp.outputs["Is Camera Ray"], ms.inputs[0])
        L(bg.outputs[0], ms.inputs[1])
        L(bg2.outputs[0], ms.inputs[2])
        L(ms.outputs[0], out.inputs["Surface"])
    return w


def sun(az, el, energy, color="#ffffff", angle=1.5, name="sun", shadow=True):
    """sun coming FROM azimuth az / elevation el. shadow=False -> a fill, it lights but casts nothing"""
    from mathutils import Vector
    ld = bpy.data.lights.new(name, "SUN")
    ld.energy = energy
    ld.color = lin(color)[:3]
    ld.angle = math.radians(angle)
    ld.use_shadow = shadow
    o = link(bpy.data.objects.new(name, ld))
    d = -Vector((math.cos(math.radians(el)) * math.cos(math.radians(az)),
                 math.cos(math.radians(el)) * math.sin(math.radians(az)),
                 math.sin(math.radians(el))))
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = d.to_track_quat("-Z", "Y")
    o["dir_from"] = tuple(-d)
    return o


def render_settings(samples=160, w=1080, h=1920, pct=100):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"          # this machine has no OptiX/HIP device
    sc.cycles.samples = samples
    sc.cycles.seed = 0
    sc.cycles.use_animated_seed = False
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    try:
        sc.cycles.denoising_prefilter = "ACCURATE"
        sc.cycles.denoising_quality = "HIGH"
    except Exception:
        pass
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 4
    sc.cycles.volume_bounces = 0
    sc.cycles.transparent_max_bounces = 32
    sc.cycles.sample_clamp_indirect = 8.0
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.render.use_motion_blur = False
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = pct
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_depth = "16"
    sc.render.film_transparent = False
