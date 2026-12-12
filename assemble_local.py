"""Joins the beats the GitHub Actions run produced into one film, and lays the narration under it.

Each beat is its own mp4 (1080x1920, 24 fps, no audio) because each beat is its own job. This puts them back in
order, checks the total against beats.json, and muxes voice/voice.wav.

  python ci/assemble_local.py --beats beats --out super-saiyan.mp4
  python ci/assemble_local.py --beats beats --out super-saiyan.mp4 --video-only
"""
import argparse, json, glob, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
STORY = os.path.dirname(HERE)

# the narration comes out of ElevenLabs at -17 LUFS with peaks at -1.5 dBFS: 3 dB under what a feed plays at, so the
# film sounds quiet beside everything around it. 3 dB up, then a limiter so the loudest syllables cannot clip.
AUDIO_FILTER = "volume=3.0dB,alimiter=limit=0.841:level=false"


def find_beats_json():
    """it sits beside the story, or beside this script once the story is copied out for CI"""
    for cand in (STORY, HERE, os.getcwd()):
        p = os.path.join(cand, "beats.json")
        if os.path.exists(p):
            return p
    raise SystemExit("beats.json not found next to %s" % HERE)


def ffprobe(f):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height,nb_frames",
                          "-show_entries", "format=duration", "-of", "json", f],
                         capture_output=True, text=True).stdout
    d = json.loads(out)
    v = [s for s in d["streams"] if s.get("width")][0]
    return int(v["nb_frames"]), int(v["width"]), int(v["height"]), float(d["format"]["duration"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--beats", default="beats", help="folder holding beat_1.mp4 .. beat_19.mp4 (or beat-N/beat_N.mp4)")
    ap.add_argument("--out", default="super-saiyan.mp4")
    ap.add_argument("--voice", default="voice/voice.wav")
    ap.add_argument("--video-only", action="store_true")
    a = ap.parse_args()

    plan = json.load(open(find_beats_json()))
    want = {b["i"]: b for b in plan["beats"]}

    found = {}
    for f in glob.glob(os.path.join(a.beats, "**", "beat_*.mp4"), recursive=True):
        try:
            i = int(os.path.basename(f).split("_")[1].split(".")[0])
        except (IndexError, ValueError):
            continue
        # if two runs produced the same beat, the later file wins: it was rendered with the newer scene
        if i not in found or os.path.getmtime(f) > os.path.getmtime(found[i]):
            found[i] = f

    missing = [i for i in sorted(want) if i not in found]
    if missing:
        print("MISSING beats:", missing)
        return 1

    lines, total = [], 0
    for i in sorted(want):
        n, w, h, dur = ffprobe(found[i])
        exp = want[i]["frames"]
        flag = "" if n == exp else "  <-- expected %d" % exp
        print("beat %2d %-12s %4d frames %5.2fs %dx%d%s" % (i, want[i]["name"], n, dur, w, h, flag))
        if n != exp:
            print("frame count does not match the plan; refusing to join")
            return 1
        lines.append("file '%s'" % os.path.abspath(found[i]).replace("'", "'\\''"))
        total += n

    print("total %d frames = %.2f s (plan: %d frames = %.2f s)"
          % (total, total / plan["fps"], plan["nframes"], plan["nframes"] / plan["fps"]))

    lst = os.path.abspath("beats.txt")
    open(lst, "w", encoding="utf-8").write("\n".join(lines) + "\n")

    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
           "-f", "concat", "-safe", "0", "-i", lst]
    if not a.video_only:
        cmd += ["-i", a.voice]
    cmd += ["-c:v", "copy"]
    if not a.video_only:
        cmd += ["-af", AUDIO_FILTER, "-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += ["-movflags", "+faststart", a.out]
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True)

    n, w, h, dur = ffprobe(a.out)
    print("WROTE %s  %dx%d  %d frames  %.2f s  %.1f MB"
          % (a.out, w, h, n, dur, os.path.getsize(a.out) / 1e6))
    return 0


if __name__ == "__main__":
    sys.exit(main())
