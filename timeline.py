"""The film's shot list: 1,496 frames at 24 fps, cut exactly where the narration cuts.

One beat = one shot = one render job (a hard cut, like the beat sheet asks). Each beat carries two kinds of setting:

  * the card  - what the character is doing (form, arms, face, ki, aura, shake)
  * the set   - where the camera stands, how big the card is in the world, and how far the card is rolled

Because every beat is its own fixed camera, nothing has to be keyframed: a beat is rendered by one Blender launch
with one set of numbers, which is also what makes it shardable on CI.

  python timeline.py            -> prints the table and writes beats.json
"""
import argparse, json, math

FPS = 24
NFRAMES = 1496

# cut points, from words.json (first word of each beat) — frame = round(t * 24) + 1
CUTS = [1, 43, 117, 273, 423, 543, 573, 684, 736, 773, 801, 839, 872, 906, 926, 1031, 1185, 1297, 1412, 1497]


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


# ---- the beats ------------------------------------------------------------------------------------------------
# dist  : camera distance in metres from the card plane (smaller = closer)
# card  : card height in metres (the figure is ~0.56 of the canvas, so 2.55 puts ~1.8 m of person in frame)
# lens  : focal length
# world : "field" (the dry-ground set) or "night" (black, one hard back light) for the opening silhouette
# roll  : degrees the card is rolled in its own plane — how a card flies
BEATS = [
    dict(i=1, name="silhouette", form="base", arms="ready", face="grin", dist=9.0, card=2.55, lens=85,
         world="field", key=0.0, emission=0.02, silhouette=True,
         note="the key sun off, the card multiplied down to a shape, the title over it: back-lit"),
    dict(i=2, name="ordinary", form="base", arms="ready", face="grin", dist=9.0, card=2.55, lens=85,
         world="field", key=1.75, note="ordinary person, lit."),
    dict(i=3, name="hidden-power", form="base", arms="ready", face="grin", charge=0.30, dist=7.4, card=2.55,
         lens=100, world="field", key=1.75, note="power glowing inside an ordinary body."),
    dict(i=4, name="training", form="base", arms="up", face="grit", charge=0.45, shake=1.0, dist=7.4, card=2.55,
         lens=100, world="field", key=1.75, note="three training poses, shaking."),
    dict(i=5, name="surge", form="base", arms="ready", face="grit", charge=1.0, shake=1.0, dist=5.6, card=2.55,
         lens=120, world="field", key=1.75, note="close on the face, energy gathering."),
    dict(i=6, name="pre-boom", form="base", arms="ready", face="grit", charge=1.0, shake=1.0, dist=5.6, card=2.55,
         lens=120, world="field", key=1.75, note="hold the pre-blast frame."),
    dict(i=7, name="transform", form="ss1", arms="up", face="grit", dist=7.0, card=2.55, lens=95,
         world="field", key=1.75, note="the flash on 'boom', then gold hair, then the aura."),
    dict(i=8, name="hero-ss1", form="ss1", arms="forward", face="grit", dist=9.0, card=2.55, lens=85,
         world="field", key=1.75, note="hero pose, wide. First ladder rung."),
    dict(i=9, name="fly", form="ss1", arms="forward", face="grit", roll=-9, dist=10.0, card=2.55, lens=95,
         world="field", key=1.75, lift=0.9,
         note="powers list: fly. A 72-degree roll laid the card on its side: its bounding box came out 2.85 m wide "
              "against a 1.52 m frame, so the head and legs were both cropped. 9 degrees reads as leaning into the "
              "air and keeps the whole body in shot."),
    dict(i=10, name="faster", form="ss1", arms="forward", face="grit", roll=-9, dist=9.8, card=2.55, lens=95,
         world="field", key=1.75, lift=0.9, note="powers list: faster than the eye. Same frame as the fly beat, tighter by 0.2 m."),
    dict(i=11, name="attacks", form="ss1", arms="forward", face="grit", dist=7.0, card=2.55, lens=105,
         world="field", key=1.75, note="powers list: attacks."),
    dict(i=12, name="sense", form="ss1", arms="ready", face="grin", dist=6.2, card=2.55, lens=110,
         world="field", key=1.75, note="powers list: sense energy."),
    dict(i=13, name="blasts", form="ss1", arms="up", face="grit", dist=7.6, card=2.55, lens=95,
         world="field", key=1.75, note="powers list: fire gigantic blasts."),
    dict(i=14, name="stare", form="ss1", arms="ready", face="grit", dist=5.4, card=2.55, lens=120,
         world="field", key=1.75, note="cut hard back to a held stare."),
    dict(i=15, name="ss2", form="ss2", arms="up", face="grit", dist=8.2, card=2.55, lens=90,
         world="field", key=1.75, note="rung 2: lightning."),
    dict(i=16, name="ss3", form="ss3", arms="up", face="grit", dist=8.6, card=2.55, lens=85,
         world="field", key=1.75, note="rung 3: the hair erupts, then the body sags."),
    dict(i=17, name="god-blue", form="god", arms="ready", face="grit", dist=8.0, card=2.55, lens=90,
         world="field", key=1.75, note="two rungs two seconds apart: God, then Blue."),
    dict(i=18, name="ui", form="ui", arms="ready", face="grin", dist=8.0, card=2.55, lens=90,
         world="field", key=1.75, note="rung 5: calm, silver."),
    dict(i=19, name="payoff", form="ui", arms="ready", face="grin", dist=10.4, card=2.55, lens=75,
         world="field", key=1.75, note="widest frame. Hold on 'disaster'."),
]

# FLASH: the frame the change lands on screen (10-12 frames of lead on the spoken word).
# NAME : the frame the spoken form name begins, where the lower third appears (from words.json).
FLASH = {"ss1": 576, "ss2": 963, "ss3": 1045, "god": 1239, "blue": 1276, "ui": 1310}
NAME = {"ss1": 715, "ss2": 973, "ss3": 1055, "god": 1249, "blue": 1286, "ui": 1320}


def bounds():
    return [(CUTS[k], CUTS[k + 1] - 1) for k in range(len(BEATS))]


def beat_at(f):
    for (f0, f1), b in zip(bounds(), BEATS):
        if f0 <= f <= f1:
            return b, f0, f1
    return BEATS[-1], CUTS[-2], NFRAMES


def flash_at(f):
    """a 3-frame white lift on every transformation: 1.0 -> 0.67 -> 0.33, the frame before the new form reads."""
    for k in ("ss1", "ss2", "ss3", "god", "blue", "ui"):
        r = FLASH[k]
        if r - 1 <= f <= r + 1:
            return (1.0, 0.67, 0.33)[f - (r - 1)]
    return 0.0


def form_at(f):
    """which form is on screen, taking the change frames as hard cuts"""
    if f >= FLASH["ui"]:
        return "ui"
    if f >= FLASH["blue"]:
        return "blue"
    if f >= FLASH["god"]:
        return "god"
    if f >= FLASH["ss3"]:
        return "ss3"
    if f >= FLASH["ss2"]:
        return "ss2"
    if f >= FLASH["ss1"]:
        return "ss1"
    return "base"


def spec(f):
    """what the card should be doing at frame f"""
    b, f0, f1 = beat_at(f)
    u = (f - f0) / max(1, (f1 - f0))
    s = dict(form=form_at(f), arms=b["arms"], face=b["face"], t=f / FPS, beat=b["i"], shot=b["name"])
    if b.get("charge"):
        s["charge"] = b["charge"] * (0.55 + 0.45 * ease(u))
    if b.get("shake"):
        s["shake"] = min(1.0, 0.35 + 0.65 * ease(u)) * b["shake"]

    if b["i"] == 7:                                   # transform: the aura opens out, then the ki gathers
        s["aura_mult"] = 0.55 + 0.75 * ease(u)
        s["blast_at"] = (1.30, 0.42, 0.10 + 0.62 * ease(max(0.0, (u - 0.45) / 0.55)))
    if b["i"] == 13:                                  # "fire gigantic blasts"
        s["blast_at"] = (1.30, 0.42, 0.14 + 0.58 * ease(u))
    if b["i"] == 16 and u > 0.62:                     # the cost: the body sags on "consuming"
        s["arms"] = "ready"
    if b["i"] == 17 and f >= FLASH["blue"]:
        s["form"] = "blue"
    if b["i"] == 18:
        s["aura_mult"] = 0.6                          # Ultra Instinct barely glows
    if b["i"] == 19:
        s["aura_mult"] = 0.45
    if flash_at(f):
        s["flash"] = flash_at(f)
    return s


def set_of(f):
    b, f0, f1 = beat_at(f)
    return dict(world=b["world"], dist=b["dist"], card=b["card"], lens=b["lens"], key=b.get("key", 1.75),
                roll=b.get("roll", 0.0), emission=b.get("emission", 0.8),
                silhouette=b.get("silhouette", False), lift=b.get("lift", 0.0), beat=b["i"])


# the question the film opens on, over the silhouette (beat 1 only)
TITLE = ["WHAT IF YOU BECAME", "A SUPER SAIYAN?"]
TITLE_UNTIL = CUTS[1] - 1


def title_of(f):
    return TITLE if f <= TITLE_UNTIL else None


def text_of(f):
    """form names only, same place every time, so the escalation is the only thing that changes"""
    names = {"ss1": "SUPER SAIYAN", "ss2": "SUPER SAIYAN 2", "ss3": "SUPER SAIYAN 3",
             "god": "SUPER SAIYAN GOD", "blue": "SUPER SAIYAN BLUE", "ui": "ULTRA INSTINCT"}
    order = ["ss1", "ss2", "ss3", "god", "blue", "ui"]
    for k, nxt in zip(order, order[1:] + [None]):
        r = NAME[k]
        end = r + 40 if nxt is None else min(r + 40, NAME[nxt] - 2, FLASH[nxt] - 2)
        if r - 4 <= f <= end:
            return names[k]
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default="beats.json")
    a = ap.parse_args()
    rows = []
    for (f0, f1), b in zip(bounds(), BEATS):
        rows.append(dict(i=b["i"], name=b["name"], f0=f0, f1=f1, frames=f1 - f0 + 1, world=b["world"],
                         dist=b["dist"], card=b["card"], lens=b["lens"], roll=b.get("roll", 0.0),
                         key=b.get("key", 1.75), emission=b.get("emission", 0.8),
                         silhouette=b.get("silhouette", False), lift=b.get("lift", 0.0), note=b["note"]))
    json.dump(dict(fps=FPS, nframes=NFRAMES, beats=rows), open(a.json, "w"), indent=1)
    w = max(len(r["name"]) for r in rows)
    print("%-3s %-*s %6s %6s %5s %5s %5s %5s" % ("#", w, "beat", "from", "to", "secs", "dist", "lens", "roll"))
    for r in rows:
        print("%-3d %-*s %6d %6d %5.1f %5.1f %5.0f %5.0f" % (r["i"], w, r["name"], r["f0"], r["f1"],
                                                             r["frames"] / FPS, r["dist"], r["lens"], r["roll"]))
    print("total", sum(r["frames"] for r in rows), "frames =", round(sum(r["frames"] for r in rows) / FPS, 2), "s")


if __name__ == "__main__":
    main()
