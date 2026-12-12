"""Paints the card sequence the Blender scene plays: charge -> flash -> transform -> ki blast.

  python seq.py seq --fps 24 --start 1 --end 120

Writes seq/card_####.png (the character, lit like any card) and seq/glow_####.png (the aura and the ki, on their own
emissive plane), plus seq/timing.json. Everything is the kit's own brush; the acting is in-plane, which is exactly how a
card moves.
"""
import argparse, json, math, os
import numpy as np
from PIL import Image
import saiyan as S

ap = argparse.ArgumentParser()
ap.add_argument("out", nargs="?", default="seq")
ap.add_argument("--fps", type=int, default=24)
ap.add_argument("--start", type=int, default=1)
ap.add_argument("--end", type=int, default=120)
ap.add_argument("--scale", type=float, default=1.0)
ap.add_argument("--only", default="", help="comma-separated frame numbers (a few hero poses instead of a range)")
ap.add_argument("--film", action="store_true", help="use timeline.py (the real 62 s cut) instead of the 5 s test")
ap.add_argument("--beat", type=int, default=0, help="paint only this beat's frames (implies --film)")
ap.add_argument("--renumber", action="store_true",
                help="save the painted frames as card_0001..card_000N (Blender's sequence lookup only advances "
                     "inside a 1..N window, whatever the filenames say)")
a = ap.parse_args()
FPS = a.fps
if a.beat:
    a.film = True
if a.film:
    import timeline as T
    FPS = T.FPS


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def spec(f):
    """f is the frame number, 1-based. Returns what the card should be doing at that moment."""
    if f <= 24:                                   # 0-1.0 s: a held breath (the kit: setup >= 1 s)
        return dict(form="base", arms="ready", t=f / FPS)
    if f <= 54:                                   # 1.0-2.25 s: charge, the aura climbs
        u = ease((f - 25) / 29.0)
        return dict(form="base", arms="ready", t=f / FPS, charge=u, shake=u)
    if f <= 57:                                   # 2.25-2.4 s: the flash
        return dict(flash=1.0 - (f - 55) / 3.0)
    if f <= 78:                                   # 2.4-3.25 s: transformed, arms up, ki gathering
        u = ease((f - 58) / 20.0)
        return dict(form="ss1", arms="up", blast_at=(1.30, 0.42, 0.10 + 0.55 * u), t=f / FPS, aura_mult=1.0)
    if f <= 84:                                   # 3.25-3.5 s: fire
        return dict(flash=0.75 - (f - 79) / 6.0)
    return dict(form="ss1", arms="up", blast_at=(1.30, 0.42, 0.72), t=f / FPS,   # 3.5 s on: hold, aura breathes
                aura_mult=1.0 + 0.10 * math.sin((f - 85) * 0.35))


def shake_card(im, amt, f):
    """a 1-2 px jitter while charging: the body strains, the camera does not move"""
    if amt <= 0.01:
        return im
    dx = int(round(math.sin(f * 2.3) * 2.2 * amt))
    dy = int(round(math.cos(f * 3.1) * 1.6 * amt))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.alpha_composite(im, (dx, dy))
    return out


def flash_pair(k):
    """the burst, in-world: a soft halo, a solid disc and a white-hot core centred on the body — not a white
    rectangle standing in the set, and not a fog patch either"""
    k = max(0.0, min(1.0, k))
    ctr = (S.OX, S.OY + 1.9 * S.RAD)
    body = Image.new("RGBA", (S.W, S.H), (0, 0, 0, 0))
    body.alpha_composite(S.blast_card(ctr, 1.92 * S.RAD, (255, 252, 236), int(255 * k), power=0.55))
    body.alpha_composite(S.blast_card(ctr, 1.05 * S.RAD, (255, 255, 250), int(255 * k), power=0.30))
    glow = Image.new("RGBA", (S.W, S.H), (0, 0, 0, 0))
    glow.alpha_composite(S.blast_card(ctr, 1.92 * S.RAD, (255, 250, 226), int(200 * k), power=2.0))
    return body, glow


def main():
    os.makedirs(a.out, exist_ok=True)
    rows = []
    cache = {}
    if a.only:
        frames = [int(v) for v in a.only.split(",") if v.strip()]
    elif a.beat:
        f0, f1 = T.bounds()[a.beat - 1]
        frames = list(range(f0, f1 + 1))
    else:
        frames = list(range(a.start, a.end + 1))
    pick = T.spec if a.film else spec
    for i, f in enumerate(frames, start=1):
        s = pick(f)
        if "flash" in s:
            # during the burst the character is a straining silhouette, and the white-out is done in finish.py:
            # a card can only be as wide as the card, so an in-world ball just reads as fog
            S.FORMS["base"]["aura_a"] = 0.34
            key = ("base", "ready", "grit")
            if key not in cache:
                cache[key] = S.card("base", arms="ready", layer="body", face="grit")
            body = S.card("base", layer="energy", arms="ready", aura_mult=1.25)
            body.alpha_composite(cache[key])
            form = "flash"
        else:
            form = s["form"]
            S.FORMS["base"]["aura_a"] = 0.34 * s.get("charge", 0.0) if form == "base" else 0.0
            face = "grit" if (form != "base" or s.get("charge", 0) > 0.05) else None
            key = (form, s["arms"], face)
            if key not in cache:                       # the body only changes when the pose does
                cache[key] = S.card(form, arms=s["arms"], layer="body", face=face)
            body = S.card(form, layer="energy", arms=s["arms"], blast_at=s.get("blast_at"),
                          t=s.get("t", 0.0), aura_mult=s.get("aura_mult", 1.0))
            body.alpha_composite(cache[key])
            body = shake_card(body, s.get("shake", 0.0), f)
        if a.scale != 1.0:
            w, h = int(S.W * a.scale), int(S.H * a.scale)
            body = body.resize((w, h), Image.LANCZOS)
            glow = glow.resize((w, h), Image.LANCZOS)
        body.save(os.path.join(a.out, "card_%04d.png" % (i if a.renumber else f)))
        rows.append({"f": f, "form": form, "flash": s.get("flash", 0.0)})
        print("frame", f, form, flush=True)
    json.dump({"fps": FPS, "start": a.start, "end": a.end, "rows": rows},
              open(os.path.join(a.out, "timing.json"), "w"), indent=0)


if __name__ == "__main__":
    main()
