"""Cuts the rendered frames and the narration into one vertical file.

  python assemble.py dbg/seq/ out/ss1_clip.mp4 --vo ..\\..\\..\\deliverables\\saiyan-explainer\\voice\\voice.wav --offset 23.8

--offset is where this clip starts inside the voice track (seconds), so the words land on the pictures: the SS1
transformation is beat 7 of the beat sheet, 23.8 s in.
"""
import argparse, os, subprocess, shutil, glob

ap = argparse.ArgumentParser()
ap.add_argument("frames")
ap.add_argument("out")
ap.add_argument("--pattern", default="card_%04d.png")
ap.add_argument("--fps", type=int, default=24)
ap.add_argument("--vo", default="")
ap.add_argument("--offset", type=float, default=0.0)
ap.add_argument("--first", type=int, default=1)
a = ap.parse_args()

ff = shutil.which("ffmpeg") or r"C:\Program Files\ffmpeg\bin\ffmpeg.exe"
frames = sorted(glob.glob(os.path.join(a.frames, "*.png")))
print("frames", len(frames), "from", a.frames)
assert frames, "no frames found"

cmd = [ff, "-y", "-framerate", str(a.fps), "-start_number", str(a.first),
       "-i", os.path.join(a.frames, a.pattern)]
if a.vo:
    cmd += ["-ss", str(a.offset), "-t", str(len(frames) / a.fps), "-i", a.vo]
cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p"]
if a.vo:
    cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
cmd += [a.out]
print(" ".join(cmd))
subprocess.run(cmd, check=True)
print("WROTE", a.out, os.path.getsize(a.out) // 1024, "KB")
