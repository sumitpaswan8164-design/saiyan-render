"""Checks that the finished film actually moves in every shot.

A beat is rendered as a stack of painted cards, so it is possible for a shot to come out as one still image held
for seconds (the camera push off, the card pose constant). That reads as a broken video, not a style, and no
frame-count check catches it. This decodes the film at a small size, measures how much each frame differs from the
one before, and reports every beat that is effectively frozen.

  python ci/check_motion.py super-saiyan.mp4
  python ci/check_motion.py super-saiyan.mp4 --json motion.json
"""
import argparse, json, os, subprocess, sys

import numpy as np

W, H = 108, 192           # big enough to see a dolly, small enough to decode the whole film in seconds
MOVING = 0.05             # mean change per pixel that counts as "the picture changed" (0-255 scale)
SPAN = 0.8                # first frame vs last: a slow dolly moves little per frame but changes the shot


def find_beats_json():
    here = os.path.dirname(os.path.abspath(__file__))
    for cand in (here, os.path.dirname(here), os.getcwd()):
        p = os.path.join(cand, "beats.json")
        if os.path.exists(p):
            return p
    raise SystemExit("beats.json not found next to %s" % here)


def frames(path):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", "scale=%d:%d" % (W, H),
                        "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True)
    a = np.frombuffer(p.stdout, np.uint8)
    n = a.size // (W * H * 3)
    return a[:n * W * H * 3].reshape(n, H, W, 3).astype(np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("film")
    ap.add_argument("--json", default="")
    ap.add_argument("--min-moving", type=float, default=0.60,
                    help="fraction of a beat's frames that must change before it counts as a shot")
    a = ap.parse_args()

    plan = json.load(open(find_beats_json()))
    fps = plan["fps"]
    pix = frames(a.film)
    d = np.abs(np.diff(pix, axis=0)).mean(axis=(1, 2, 3))
    if len(pix) != plan["nframes"]:
        print("note: decoded %d frames, plan says %d" % (len(pix), plan["nframes"]))

    rows, bad = [], []
    print("%-4s %-12s %6s %8s %9s %7s" % ("beat", "name", "frames", "moving%", "med diff", "verdict"))
    for b in plan["beats"]:
        i0, i1 = b["f0"] - 1, min(b["f1"] - 1, len(pix) - 1)
        seg = d[i0:max(i1, i0)]
        if len(seg) == 0:
            continue
        moving = float((seg > MOVING).mean())
        med = float(np.median(seg))
        # a slow dolly moves too little per frame to clear MOVING but still changes the whole shot: compare the ends
        span = float(np.abs(pix[i1] - pix[i0]).mean()) if i1 > i0 else 0.0
        ok = moving >= a.min_moving or span >= SPAN
        verdict = "ok" if ok else "FROZEN"
        if not ok:
            bad.append(b["i"])
        rows.append(dict(i=b["i"], name=b["name"], frames=b["frames"], moving=round(moving * 100, 1),
                         median=round(med, 3), span=round(span, 2), verdict=verdict))
        print("%-4d %-12s %6d %7.0f%% %9.2f %6.1f %7s"
              % (b["i"], b["name"], b["frames"], moving * 100, med, span, verdict))

    still = sum(r["frames"] * (1 - r["moving"] / 100.0) for r in rows)
    print("\nmoving picture: %.1f s of %.1f s (%.0f%%); frozen shots: %s"
          % ((sum(r["frames"] for r in rows) - still) / fps, sum(r["frames"] for r in rows) / fps,
             100 * (1 - still / sum(r["frames"] for r in rows)), bad or "none"))

    if a.json:
        json.dump(dict(film=a.film, fps=fps, rows=rows, frozen=bad), open(a.json, "w"), indent=2)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
