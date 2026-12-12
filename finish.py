"""Finishes rendered frames: bloom, the white lift on the transformation frames, and the form-name lower third.

  python finish.py dbg/proof dbg/fin                                 (bloom only)
  python finish.py frames fin --timing frames/timing.json --film      (bloom + flash + form names)

A burst that fills the screen is a video effect, not a piece of set: the card can only be as wide as the card.
So the in-world burst stays body-sized, and the white-out that sells a transformation is applied here, per frame,
using the flash value seq.py recorded.
"""
import argparse, glob, json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from bloom import bloom

# same place every time, so the escalation is the only thing changing (BEAT_SHEET rule)
TEXT_Y = 0.845          # fraction of frame height, from the top
TEXT_SIZE = 0.042       # fraction of frame height
TEXT_MAX_W = 0.86       # the name is tracked caps and can outrun a 1080 px frame: shrink until it fits
TITLE_Y = 0.30          # the opening question, centred on the top third
TITLE_SIZE = 0.072
TEXT_COLOR = (255, 255, 255)
TEXT_SHADOW = (0, 0, 0)
FONTS = [
    "C:/Windows/Fonts/arialbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
]


def white_lift(im, k, strength=1.0):
    if k <= 0.01:
        return im
    a = np.asarray(im.convert("RGB"), np.float32) / 255.0
    w = np.clip(k * strength, 0, 1)
    a = a * (1.0 - w) + w
    return Image.fromarray((a.clip(0, 1) * 255).astype(np.uint8))


def _font(px):
    for p in FONTS:
        if os.path.exists(p):
            return ImageFont.truetype(p, px)
    return ImageFont.load_default(size=px)


def _tracked(d, text, px, track_ratio=0.16):
    """widths of each glyph plus the spacing between them, at this size"""
    f = _font(px)
    track = int(px * track_ratio)
    widths = [d.textlength(c, font=f) for c in text]
    return f, widths, track, sum(widths) + track * (len(text) - 1)


def _fit(d, text, start_px, max_w):
    """tracked capitals are wide, and a form name must not run off a 1080 px frame: shrink until it fits"""
    px = start_px
    while px > 8:
        f, widths, track, total = _tracked(d, text, px)
        if total <= max_w:
            return f, widths, track, total, px
        px = int(px * 0.94)
    f, widths, track, total = _tracked(d, text, px)
    return f, widths, track, total, px


def _draw_line(d, text, cx, y, f, widths, track, total, fill, shadow=None):
    x = cx - total / 2.0
    for i, c in enumerate(text):
        if shadow:
            d.text((x + 2, y + 2), c, font=f, fill=shadow)
        d.text((x, y), c, font=f, fill=fill)
        x += widths[i] + track


def lower_third(im, text):
    """tracked capitals, centred, with a shadow so it holds against sky or ground — and never wider than the frame"""
    if not text:
        return im
    im = im.convert("RGB")
    d = ImageDraw.Draw(im)
    w, h = im.size
    f, widths, track, total, px = _fit(d, text, max(10, int(h * TEXT_SIZE)), w * TEXT_MAX_W)
    _draw_line(d, text, w / 2.0, h * TEXT_Y, f, widths, track, total, TEXT_COLOR, TEXT_SHADOW)
    return im


def title_card(im, lines):
    """the opening question: centred lines in the top third, all at one size, over the silhouette"""
    im = im.convert("RGB")
    d = ImageDraw.Draw(im)
    w, h = im.size
    px = max(12, int(h * TITLE_SIZE))
    fits = []
    for line in lines:                               # every line shares the size the longest one needs
        f, widths, track, total, used = _fit(d, line, px, w * TEXT_MAX_W)
        fits.append(used)
        px = min(px, used)
    metrics = [(_line,) + _fit(d, _line, px, w * TEXT_MAX_W)[:4] for _line in lines]
    gap = int(px * 0.52)
    block = len(metrics) * px + (len(metrics) - 1) * gap
    y = h * TITLE_Y - block / 2.0
    for line, f, widths, track, total in metrics:
        _draw_line(d, line, w / 2.0, y, f, widths, track, total, TEXT_COLOR, TEXT_SHADOW)
        y += px + gap
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--timing", default="")
    ap.add_argument("--bloom-amount", type=float, default=0.85)
    ap.add_argument("--no-bloom", action="store_true")
    ap.add_argument("--offset", type=int, default=0,
                    help="added to the number in each filename, for a renamed sliver folder")
    ap.add_argument("--film", action="store_true", help="draw the form names from timeline.py")
    a = ap.parse_args()
    os.makedirs(a.dst, exist_ok=True)

    text_of = None
    title_of = None
    if a.film:
        import timeline as T
        text_of = T.text_of
        title_of = T.title_of

    flash = {}
    if a.timing and os.path.exists(a.timing):
        for row in json.load(open(a.timing))["rows"]:
            flash[int(row["f"])] = float(row.get("flash", 0.0))

    files = sorted(glob.glob(os.path.join(a.src, "*.png")))
    for i, f in enumerate(files):
        im = Image.open(f).convert("RGB")
        if not a.no_bloom:
            im = bloom(im, amount=a.bloom_amount)
        base = os.path.basename(f)
        try:
            k = int(base.split("_")[1].split(".")[0]) + a.offset
        except Exception:
            k = 0
        if title_of is not None:
            t = title_of(k)
            if t:
                im = title_card(im, t)
        if text_of is not None:
            im = lower_third(im, text_of(k))
        if k in flash and flash[k] > 0.01:
            im = white_lift(im, flash[k])
        im.save(os.path.join(a.dst, base))
        print("finish", i + 1, "/", len(files), base, flush=True)
    print("DONE", a.dst)


if __name__ == "__main__":
    main()
