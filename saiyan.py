"""Power-up kit: golden hair, aura, ki blast and a flight pose, painted from code in the kit's own brush style.

The point: the *mechanics* of a transformation are buildable (spikes, emissive aura, an energy card, an in-plane
flight rotation), so the kit's own characters can power up without borrowing anyone else's cast.

  python saiayan.py <outdir>          -> ss1/ss2/ss3/god/blue/ui .png + flight.png + power_sheet.png

Cards come out RGBA with the character's ink #1b1622, drawn at R=170 head units like kit2/rick10.py.
"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "kit2"))
import vec
import rick10 as R
from vec import Canvas, smooth, ellipse, rgba, mix, INK
from rick10 import Pen, head, eye, brow, mouth_laugh, underrobe, band, noodle, hand, foot

vec.SS = 3
RAD = float(os.environ.get("SAIYAN_RAD", 170))     # card resolution; the clip paints at ~110 for speed
W, H = int(RAD * 4.0), int(RAD * 7.4)
OX, OY = W / 2.0, RAD * 2.5

GI = "#d9451a"
GI_D = "#93290f"
BELT = "#2a2632"

FORMS = {
    "base": dict(hair="#2a2228", hi="#6a6270", lo="#1e1a20", aura="#ffcf3d", spikes=5, tall=0.0, wide=0.0, long=0.0, aura_a=0.0, bald=True),
    "ss1": dict(hair="#ffc61c", hi="#ffe487", lo="#a86205", aura="#ffc233", spikes=5, tall=0.95, wide=0.36, long=0.0, aura_a=0.44, span=80),
    "ss2": dict(hair="#ffd02e", hi="#fff2b8", lo="#aa6d05", aura="#ffcf3c", spikes=6, tall=1.25, wide=0.40, long=0.0, aura_a=0.50, span=86, bolt=True),
    "ss3": dict(hair="#ffc61c", hi="#ffe487", lo="#9c6204", aura="#ffc933", spikes=6, tall=1.15, wide=0.42, long=3.3, aura_a=0.54, span=82),
    "god": dict(hair="#e0453a", hi="#ff8f7a", lo="#8e1f16", aura="#ff6a4a", spikes=6, tall=1.05, wide=0.32, long=0.0, aura_a=0.36, aura_r=1.10, span=82),
    "blue": dict(hair="#2fb8ff", hi="#d6f2ff", lo="#0f6a9c", aura="#3cc6ff", spikes=6, tall=1.10, wide=0.34, long=0.0, aura_a=0.34, aura_r=1.12, span=82),
    "ui": dict(hair="#f4f8ff", hi="#ffffff", lo="#8d9bb2", aura="#dbe8ff", spikes=6, tall=1.02, wide=0.30, long=0.0, aura_a=0.13, aura_r=0.78, calm=True, span=80),
}


def pen(cv):
    return Pen(cv, OX, OY, RAD)


# ------------------------------------------------------------------ figure
def figure(pn, arms="ready", face="grin"):
    """the kit's own fighter: white wonky head, bean gi, ink noodle limbs. No borrowed character."""
    R.part(pn, "all")
    # legs first (behind the body)
    for sx in (-1, 1):
        pn.line([(sx * 0.24, 2.42), (sx * 0.34, 3.25), (sx * 0.30, 4.02)], 0.078)
        foot(pn, sx * 0.30, 4.10, sx)
    m = underrobe(pn, -0.62, 0.62, 1.02, 2.55, GI)
    band(pn, m, -0.62, 0.62, 1.86, 2.04, BELT)
    band(pn, m, -0.62, 0.62, 1.02, 1.16, mix(GI, "#ffffff", 0.22))
    band(pn, m, -0.62, 0.62, 2.38, 2.55, GI_D)

    # arms: one cocked back, one forward — reads as a fighting stance before anything else happens
    if arms == "ready":
        left = [(0.55, 1.18), (0.96, 1.52), (0.86, 1.92)]
        right = [(-0.55, 1.18), (-0.98, 1.62), (-0.84, 1.18)]
        lh, rh = (0.86, 1.96), (-0.84, 1.12)
    elif arms == "up":
        left = [(0.55, 1.16), (1.00, 1.05), (1.16, 0.62)]
        right = [(-0.55, 1.16), (-1.00, 1.05), (-1.16, 0.62)]
        lh, rh = (1.18, 0.56), (-1.18, 0.56)
    else:  # "forward": both hands out, for the flight card
        left = [(0.55, 1.18), (1.02, 1.34), (1.30, 1.30)]
        right = [(-0.55, 1.18), (-1.02, 1.34), (-1.30, 1.30)]
        lh, rh = (1.34, 1.30), (-1.34, 1.30)
    for pts in (left, right):
        pn.line(pts, 0.072)
    hand(pn, lh[0], lh[1], 0.085)
    hand(pn, rh[0], rh[1], 0.085)

    hm = head(pn, ry=1.04)
    if face == "grit":                    # clenched: this is effort, not a party
        eye(pn, -0.25, 0.02, 0.105, 0.115, -0.20, clip=hm)
        eye(pn, 0.23, 0.0, 0.10, 0.115, -0.08, clip=hm)
        brow(pn, -0.44, -0.34, -0.08, -0.10, clip=hm)
        brow(pn, 0.06, -0.10, 0.42, -0.34, clip=hm)
        mouth_grit(pn, 0.02, 0.36, 0.30, 0.22, clip=hm)
    else:
        eye(pn, -0.25, 0.02, 0.105, 0.15, -0.18, clip=hm)
        eye(pn, 0.23, 0.0, 0.10, 0.15, -0.06, clip=hm)
        brow(pn, -0.38, -0.24, -0.10, -0.28, clip=hm)
        brow(pn, 0.08, -0.28, 0.36, -0.22, clip=hm)
        mouth_laugh(pn, 0.04, 0.30, 0.34, 0.30, tilt=-0.10, clip=hm)
    return hm


def mouth_grit(pn, x, y, w, h, clip=None):
    """shouting: a dark lens with the top row of teeth showing — effort, not a grin"""
    pts = [(x - w, y - h * 0.26), (x - w * 0.56, y - h * 0.82), (x + w * 0.56, y - h * 0.82), (x + w, y - h * 0.26),
           (x + w * 0.56, y + h * 0.86), (x - w * 0.56, y + h * 0.86)]
    m = pn.cv.shape(pn.P(pts), "#3a2328", INK, pn.w(0.05))
    pn.cv.blob(pn.P([(x - w * 0.80, y - h * 0.80), (x + w * 0.80, y - h * 0.80),
                     (x + w * 0.70, y - h * 0.34), (x - w * 0.70, y - h * 0.34)]), "#f7f1ea", clip=m)
    pn.cv.blob(pn.P([(x - w * 0.55, y + h * 0.30), (x + w * 0.55, y + h * 0.30),
                     (x + w * 0.40, y + h * 0.80), (x - w * 0.40, y + h * 0.80)]), "#c4515a", clip=m,
               opacity=0.9, blur=0.02)
    return m


# ------------------------------------------------------------------ hair
def _cap():
    """the crown line the hair grows from (head units, y down)"""
    return [(-0.94, 0.12), (-0.86, -0.48), (-0.58, -0.88), (-0.20, -1.02),
            (0.20, -1.02), (0.58, -0.88), (0.86, -0.48), (0.94, 0.12)]


def _spikes(cap, n, tall, wide, seed=1.7):
    """zigzag of spikes standing on the cap: each apex leans and its neighbours take the valley between"""
    out = []
    xs = [-0.94 + 1.88 * i / (n - 1) for i in range(n)]
    for i, x in enumerate(xs):
        u = x / 0.94
        # the cap height at this x (a shallow arc)
        y0 = -0.55 - 0.47 * math.cos(u * 1.25)
        h = tall * (0.55 + 0.45 * math.cos(u * 1.15)) * (1.0 + 0.22 * math.sin(i * 2.1 + seed))
        lean = wide * math.sin(i * 1.9 + seed) + 0.30 * u
        tip = (x + lean, y0 - h)
        # two roots either side, so spikes are broad at the base and sharp at the tip
        r1 = (x - 0.20, y0 + 0.10)
        r2 = (x + 0.20, y0 + 0.10)
        out.append((r1, tip, r2))
    return out


def hair_front(pn, form):
    """the mane: one silhouette per animator's habit — blades swept up and back off the skull, and a fringe of
    overlapping locks over the brow. Blades vary in length and all lean the same way, which is what stops it
    reading as a sunburst."""
    f = FORMS[form]
    span = math.radians(f.get("span", 82))
    tall, wide, n = f["tall"], f["wide"], f["spikes"]
    LEN = [1.00, 0.70, 1.14, 0.86, 1.22, 0.74, 1.04, 0.90]

    # 1) valleys on the skull, one blade between each pair, every tip leaning the same way (blown back)
    n_v = n + 1
    angles = []
    for i in range(n_v):
        a_ = -span + 2 * span * i / n
        angles.append(a_ + wide * 0.10 * math.sin(i * 2.3))
    pts, tips = [], []
    for i in range(n_v):
        rv = 1.01 + 0.03 * math.sin(i * 1.7)
        pts.append((math.sin(angles[i]) * rv, -math.cos(angles[i]) * rv))
        if i < n_v - 1:
            u = 2.0 * i / max(1, n_v - 2) - 1.0
            ln = LEN[i % len(LEN)] * (0.92 + 0.08 * math.cos(u * 1.3))
            r = 1.04 + tall * ln
            ang = (angles[i] + angles[i + 1]) * 0.5 + wide * (0.52 + 0.22 * u)
            p = (math.sin(ang) * r, -math.cos(ang) * r)
            pts.append(p)
            tips.append(p)

    # 2) the fringe: three broad locks over the brow, not a sawtooth. tips stop just above the eyebrows.
    fringe = [(1.00, 0.04), (0.97, -0.24), (0.88, -0.34), (0.74, -0.52), (0.60, -0.36), (0.44, -0.30),
              (0.24, -0.50), (0.02, -0.28), (-0.20, -0.32), (-0.42, -0.52), (-0.62, -0.34),
              (-0.80, -0.40), (-0.94, -0.24), (-1.00, 0.02)]
    m = pn.cv.shape(pn.P(pts + fringe), pn.grad(f["hi"], f["lo"], (0, -1.7), (0, -0.1)), INK, pn.w(0.04))

    # 3) strands: ink from every valley inward, a light line up each blade — a silhouette alone reads as a hat
    for a_ in angles:
        p0 = (math.sin(a_) * 1.01, -math.cos(a_) * 1.01)
        p1 = (math.sin(a_) * 0.55, -math.cos(a_) * 0.55)
        pn.line([p0, p1], 0.024, rgba(INK, 175), clip=m)
    for (px, py) in tips:
        th = math.atan2(px, -py)
        base = (math.sin(th - 0.10) * 0.99, -math.cos(th - 0.10) * 0.99)
        pn.line([base, ((base[0] + px) * 0.5, (base[1] + py) * 0.5), (px - 0.02, py + 0.10)],
                0.017, rgba(f["lo"], 140), clip=m)

    # 3) two temple strands, so it is loose, not a helmet
    for x, d in ((-0.90, -1), (0.88, 1)):
        pn.line([(x, -0.40), (x + d * 0.12, 0.02), (x + d * 0.04, 0.46)], 0.048, INK)
        pn.line([(x, -0.40), (x + d * 0.12, 0.02), (x + d * 0.04, 0.46)], 0.022, f["hi"])

    if f.get("bolt"):
        for (x0, y0, s) in ((-1.20, -1.55, 1.0), (1.12, -1.85, 0.8), (0.30, -2.20, 0.7)):
            pn.cv.blob(pn.P([(x0, y0), (x0 + 0.16 * s, y0 + 0.26 * s), (x0 + 0.02 * s, y0 + 0.24 * s),
                             (x0 + 0.20 * s, y0 + 0.62 * s), (x0 - 0.02 * s, y0 + 0.34 * s),
                             (x0 + 0.10 * s, y0 + 0.32 * s)]), "#fffbe8", opacity=0.95, blur=0.008)
    return None


def hair_back(pn, form):
    """SS3's floor-length mane, drawn behind the body: tapered, ragged at the bottom, strands picked out"""
    f = FORMS[form]
    if not f["long"]:
        return
    L = f["long"]
    left, right = [], []
    steps = 9
    for i in range(steps + 1):
        t = i / steps
        # sides bulge out then taper to a ragged tail
        wid = 0.92 + 0.55 * math.sin(min(1.0, t * 1.25) * math.pi * 0.85)
        y = -0.45 + t * (L + 0.55)
        jog = 0.10 * math.sin(i * 3.1) * t
        left.append((-(wid + jog), y))
        right.append(((wid - jog) * 0.96, y))
    # ragged bottom: a few tongues of hair between the two sides
    bottom = [(-0.55, L + 0.35), (-0.20, L + 0.05), (0.05, L + 0.40), (0.34, L + 0.02), (0.62, L + 0.30)]
    pts = left + bottom + right[::-1]
    pn.cv.blob(pn.P(pts), pn.grad(f["hi"], f["lo"], (0, -0.5), (0, 0.5 + L)), None, 1.0)
    pn.cv.stroke(pn.P(pts), INK, pn.w(0.05))
    for i in range(-4, 5):
        x = i * 0.30
        pn.line([(x * 0.9, -0.20), (x * 1.16, 0.7 + L * 0.42), (x * 1.02, 0.55 + L * 0.92)], 0.028, rgba(f["lo"], 180))



# ------------------------------------------------------------------ aura
def _flame(cx, cy, rx, ry, n=30, spike=0.34, seed=0.0):
    pts = []
    for i in range(n * 2):
        a = math.pi * 2 * i / (n * 2) + seed
        s = 1.0 if i % 2 == 0 else 1.0 + spike * (0.75 + 0.5 * math.sin(i * 1.7 + seed * 3))
        pts.append((cx + math.cos(a) * rx * s, cy + math.sin(a) * ry * s))
    return pts


def _blade(cx, cy, phi, rx, ry, length, w0, drag):
    """one tongue of flame: base on the ellipse, tapering to a bent tip, emitted along the ellipse normal"""
    bx, by = cx + math.cos(phi) * rx, cy + math.sin(phi) * ry
    nx, ny = math.cos(phi) / rx, math.sin(phi) / ry
    L = math.hypot(nx, ny) or 1.0
    nx, ny = nx / L, ny / L
    tx, ty = -ny, nx
    mx, my = bx + nx * length * 0.55 + tx * drag * 0.35, by + ny * length * 0.55 + ty * drag * 0.35
    tip = (bx + nx * length + tx * drag, by + ny * length + ty * drag)
    return [(bx + tx * w0, by + ty * w0), (mx + tx * w0 * 0.55, my + ty * w0 * 0.55), tip,
            (mx - tx * w0 * 0.55, my - ty * w0 * 0.55), (bx - tx * w0, by - ty * w0)]


def aura(pn, form, t=0.0, mult=1.0):
    """flame, not halo: a ring of tapered tongues emitted from an ellipse around the body, faded by a radial ramp so
    the tips dissolve. The middle stays clear, so the character reads inside its own light."""
    f = FORMS[form]
    a = f["aura_a"] * mult
    if a <= 0.004:
        return
    calm = f.get("calm")
    rr = f.get("aura_r", 1.0)
    cx, cy = 0.0, 1.95
    rx, ry = 1.02 * rr, 2.10 * rr
    mask = Image.new("L", (pn.cv.w, pn.cv.h), 0)
    n = 20 if calm else 46
    dr = ImageDraw.Draw(mask)
    conv = lambda q: (pn.ox + q[0] * pn.R, pn.oy + q[1] * pn.R)
    for i in range(n):
        phi = -math.pi + 2 * math.pi * i / n + 0.12 * math.sin(i * 2.7 + t * 0.9)
        rise = (1.0 - math.sin(phi)) * 0.5           # 1 at the top of the flame, 0 at the bottom
        ln = (0.30 if calm else 0.64) + 0.62 * (0.5 + 0.5 * math.sin(i * 1.9 + t * 1.7))
        ln *= 0.64 + 0.76 * rise
        if i % 5 == 0:
            ln *= 1.30
        w0 = (0.13 + 0.06 * math.sin(i * 3.3)) * (0.6 if calm else 1.0)
        pts = _blade(cx, cy, phi, rx, ry, ln * rr, w0, 0.24 * math.sin(i * 2.1 + t))
        dr.polygon([conv(q) for q in pts], fill=255)
    soft = mask.filter(ImageFilter.GaussianBlur(0.032 * pn.R))
    # the ramp is computed once, small, then carried up to the supersampled canvas
    yy, xx = np.mgrid[0:pn.cv.h, 0:pn.cv.w].astype(np.float32)
    hx = (xx - pn.ox) / pn.R
    hy = (yy - pn.oy) / pn.R
    e = np.sqrt(((hx - cx) / rx) ** 2 + ((hy - cy) / ry) ** 2)
    ramp = np.clip((2.05 - e) / 1.05, 0.0, 1.0) ** 1.5
    inner = np.clip((1.22 - e) / 0.30, 0.0, 1.0) ** 1.0
    SS = pn.cv.im.size
    a_out = (np.asarray(soft, np.float32) / 255.0) * ramp * (a * 255 * 0.85)
    a_in = (np.asarray(soft, np.float32) / 255.0) * ramp * (a * 255 * 2.10)
    a_core = (np.asarray(soft, np.float32) / 255.0) * inner * (a * 255 * 1.45)
    for arr, col in ((a_out, mix(f["aura"], "#ff5e00", 0.72)), (a_in, mix(f["aura"], "#ff8c00", 0.45)),
                     (a_core, f["hi"])):
        m8 = Image.fromarray(arr.clip(0, 255).astype(np.uint8)).resize(SS, Image.BILINEAR)
        pn.cv.paint(m8, rgba(col, 255))


# ------------------------------------------------------------------ ki blast
def blast(pn, x, y, r, core="#fffdf0", edge="#ffcf3d", t=0.0, halo=True):
    """a ball of light: ragged rim first, then the gold body, then the white-hot middle. Order matters — the
    spike ring is a filled star, so drawing it last paints opaque orange over the core and the ball reads flat."""
    ctr = pn.P([(x, y)])[0]
    rr = r * RAD
    if halo:
        pn.cv.blob(ellipse(ctr[0], ctr[1], rr * 1.42, rr * 1.42, n=64), rgba(edge, 255), None,
                   opacity=0.55, blur=rr * 0.35)
    # ragged rim, under everything
    spikes = []
    for i in range(36):
        a = math.pi * 2 * i / 36
        s = 1.0 if i % 2 == 0 else 1.0 + 0.18 * (0.6 + 0.4 * math.sin(i * 1.3 + t))
        spikes.append((ctr[0] + math.cos(a) * rr * s, ctr[1] + math.sin(a) * rr * s))
    pn.cv.blob(spikes, rgba(mix(edge, "#ff6a00", 0.55), 235), None, opacity=1.0, blur=RAD * 0.006)
    # gold body
    pn.cv.blob(ellipse(ctr[0], ctr[1], rr, rr, n=64), rgba(edge, 255), None, 1.0)
    pn.cv.blob(ellipse(ctr[0], ctr[1], rr * 0.58, rr * 0.58, n=64),
               pn.cv.radial(rgba(core, 235), rgba(edge, 0), ctr, rr * 0.58), None, 1.0)
    # white-hot middle
    pn.cv.blob(ellipse(ctr[0], ctr[1], rr * 0.30, rr * 0.30, n=48), rgba(core, 255), None, 1.0, blur=RAD * 0.01)


# ------------------------------------------------------------------ cards
def card(form, arms="ready", blast_at=None, t=0.0, aura_mult=1.0, layer="all", face=None):
    """layer="all" -> the preview card (aura behind the character, one image);
    layer="body" / "glow" -> the two Blender planes: the character lit like any card, and the ki painted on its own
    emissive plane behind it, so the aura blooms as light instead of washing the paint."""
    cv = Canvas(W, H)
    pn = pen(cv)
    if layer in ("all", "energy", "glow"):
        aura(pn, form, t, aura_mult * (3.0 if layer == "glow" else 1.0))
    if layer in ("all", "body"):
        hair_back(pn, form)
        fd = face or ("grit" if (not FORMS[form].get("bald") or aura_mult > 1.05) else "grin")
        figure(pn, arms, fd)
        if not FORMS[form].get("bald"):
            hair_front(pn, form)
    if blast_at and layer in ("all", "energy", "glow"):
        bx, by, br = blast_at
        blast(pn, bx, by, br, edge=mix(FORMS[form]["aura"], "#ffe066", 0.55), t=t, halo=(layer != "body"))
    if blast_at and layer == "body":          # the ki sits in front of the hand, not behind the card
        bx, by, br = blast_at
        blast(pn, bx, by, br * 0.92, edge=mix(FORMS[form]["aura"], "#ffe066", 0.55), t=t, halo=False)
    im = cv.out()
    if layer == "glow":       # the aura is light: lift its faint paint so emission strength can bloom it
        px = np.asarray(im).copy()
        px[..., 3] = np.clip(px[..., 3].astype(np.uint16) * 26 // 10, 0, 255)
        im = Image.fromarray(px, "RGBA")
    return im


def blast_card(ctr, radius, colour, alpha=255, power=1.4):
    """a plain radial ball of light at display resolution (used for the transformation flash)"""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.hypot(xx - ctr[0], yy - ctr[1]) / max(1.0, radius)
    a = np.clip(1.0 - d, 0.0, 1.0) ** power * (alpha / 255.0)
    arr = np.zeros((H, W, 4), np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = colour
    arr[..., 3] = (a * 255).clip(0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def flight(form, out_png, t=0.0):
    """in-plane flight: the whole card turns, exactly how the kit turns a card. Blast leads the hand."""
    im = card(form, arms="forward", t=t)
    rot = im.rotate(-72, resample=Image.BICUBIC, expand=True)
    # put the blast where the leading hand ends up (top-right of the rotated card)
    cv = Canvas(rot.width, rot.height)
    cv.im.alpha_composite(rot)
    pn = Pen(cv, 0, 0, 1.0)
    blast(pn, rot.width * 0.80, rot.height * 0.30, 0.44, edge=mix(FORMS[form]["aura"], "#ffe066", 0.55), t=t)
    cv.out().save(out_png)


def sheet(outdir):
    os.makedirs(outdir, exist_ok=True)
    jobs = [("ss1", dict()), ("ss2", dict()), ("ss3", dict()),
            ("god", dict()), ("blue", dict()), ("ui", dict())]
    tiles = []
    for name, kw in jobs:
        im = card(name, **kw)
        p = os.path.join(outdir, name + ".png")
        im.save(p)
        tiles.append(im)
        print("wrote", p)
    # one hero frame: SS1 charging a blast
    hero = card("ss1", arms="up", blast_at=(1.55, 0.55, 0.42))
    hero.save(os.path.join(outdir, "ss1_blast.png"))
    print("wrote", os.path.join(outdir, "ss1_blast.png"))
    flight("ss1", os.path.join(outdir, "flight.png"))
    print("wrote", os.path.join(outdir, "flight.png"))

    # contact sheet on the kit's backdrop grey
    tw = 300
    tiles = [t.resize((tw, int(t.height * tw / t.width))) for t in tiles]
    sw = sum(t.width for t in tiles)
    sh = max(t.height for t in tiles)
    strip = Image.new("RGBA", (sw, sh), (196, 186, 170, 255))
    x = 0
    for t in tiles:
        strip.alpha_composite(t, (x, 0)); x += t.width
    strip.convert("RGB").save(os.path.join(outdir, "power_sheet.png"))
    print("wrote", os.path.join(outdir, "power_sheet.png"))


if __name__ == "__main__":
    sheet(sys.argv[1] if len(sys.argv) > 1 else "power_out")
