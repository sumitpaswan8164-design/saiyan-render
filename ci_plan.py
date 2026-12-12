"""Prints the render matrix for GitHub Actions: one entry per beat (the plan job's output).

  python ci_plan.py                 -> all beats
  python ci_plan.py --beats 7,8,9   -> only those
"""
import argparse, json
import timeline as T


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--beats", default="all")
    a = ap.parse_args()
    want = None
    if a.beats.strip() and a.beats.strip().lower() != "all":
        want = {int(v) for v in a.beats.replace(" ", "").split(",") if v}
    inc = []
    for (f0, f1), b in zip(T.bounds(), T.BEATS):
        if want and b["i"] not in want:
            continue
        frames = f1 - f0 + 1
        # every shot creeps in at the same rate, so the camera move is the film's heartbeat rather than a per-beat
        # default: the kit's 1.4 m was tuned on a 5 s test and is a lunge on a 1.75 s shot. Capped so a long beat
        # does not end framed twice as tight as it started.
        push = round(min(1.1, 0.30 * frames / T.FPS), 2)
        inc.append(dict(i=b["i"], name=b["name"], beat=b["i"], f0=f0, f1=f1, frames=frames, off=f0 - 1,
                        push=push, lift=b.get("lift", 0.0),
                        dist=b["dist"], card=b["card"], lens=b["lens"], world=b["world"],
                        roll=b.get("roll", 0.0), emission=b.get("emission", 0.8), key=b.get("key", 1.75),
                        sil=b.get("silhouette", False)))
    print(json.dumps({"include": inc}))


if __name__ == "__main__":
    main()
