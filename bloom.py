"""Bloom for the rendered frames: the aura and the ki are light, so they should bleed into the air.

  python bloom.py dbg/proof/beat_0100.png            -> writes beat_0100_bloom.png beside it
  python bloom.py frames_dir out_dir --all           -> every png, written to out_dir

Screen-blend a blurred copy of everything above a threshold. Cheap (a few hundred ms a frame) and re-runnable
without touching Blender.
"""
import argparse, glob, os, sys
import numpy as np
from PIL import Image, ImageFilter


def bloom(im, thresh=0.86, radius=7, amount=0.55, passes=(1.0, 0.6, 0.35)):
    a = np.asarray(im.convert("RGB"), np.float32) / 255.0
    lum = a.max(axis=2, keepdims=True)
    hot = np.clip((lum - thresh) / max(1e-3, 1.0 - thresh), 0.0, 1.0)
    src = a * hot
    out = a.copy()
    for i, w in enumerate(passes):
        r = radius * (2 ** i)
        blurred = np.asarray(
            Image.fromarray((src * 255).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)),
            np.float32) / 255.0
        out = 1.0 - (1.0 - out) * (1.0 - blurred * amount * w)      # screen
    return Image.fromarray((out.clip(0, 1) * 255).astype(np.uint8))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst", nargs="?", default="")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--amount", type=float, default=0.85)
    a = ap.parse_args()
    if a.all:
        os.makedirs(a.dst, exist_ok=True)
        files = sorted(glob.glob(os.path.join(a.src, "*.png")))
        for i, f in enumerate(files):
            bloom(Image.open(f), amount=a.amount).save(os.path.join(a.dst, os.path.basename(f)))
            print("bloom", i + 1, "/", len(files), os.path.basename(f), flush=True)
    else:
        dst = a.dst or os.path.splitext(a.src)[0] + "_bloom.png"
        bloom(Image.open(a.src), amount=a.amount).save(dst)
        print("WROTE", dst)


if __name__ == "__main__":
    main()
