# Rendering the film on GitHub Actions

This laptop does ~106 s per frame at 432×768; the film is 1,496 frames. On a free public repo the same scene renders
in a few hours, because each beat is an independent job.

## What a runner does (one job per beat)

```
paint the beat's cards (1..N)  ->  Blender renders 1..N  ->  bloom + flash + form name  ->  h264 mp4
```

19 beats, so 19 jobs of 18–154 frames each. The heaviest (beat 16, SS3) is 154 frames; at ~60 s a frame on a 4-vCPU
runner that is ~2.5 h, comfortably inside the 6 h cap. Everything is CPU Cycles — no GPU, nothing to rent.

Two things worth knowing before you change the workflow:

- **Cards are painted per beat and numbered 1..N** (`seq.py --beat N --renumber`). Blender's image-sequence lookup
  only advances *inside* a 1..N window: given files named `card_0736..card_0772`, every render frame returned the
  first file. Verified locally — three frames, three identical outputs.
- **`finish.py --offset (f0 - 1)`** turns a file number back into an absolute frame number, which is what the flash
  values (`cards/timing.json`) and the form-name lower thirds (`timeline.text_of`) are keyed on. Get this wrong and
  the beat renders with no name and no white-out.
- **Every beat creeps in** (`ci_plan.py` sends a `push` per beat, 0.30 m/s of screen time, capped at 1.1 m). A card
  is a still drawing: if the camera holds, the shot is a photograph for its whole length. The first full render ran
  with `--push 0` and four shots — 6.8 s including the 3.5 s ending — came out frozen. `check_motion.py` now measures
  every shot and fails the assemble job instead of shipping that.

## One-time setup

```powershell
cd C:\cartoon-kit\rick-match\stories\90-power-kit
python ci\build_repo.py --dest C:\Users\hp\Desktop\saiyan-render
cd C:\Users\hp\Desktop\saiyan-render
git init
git add -A
git commit -m "saiyan render"
gh repo create saiyan-render --public --source . --push     # asks before creating
```

## Joining the beats yourself

The workflow's `assemble` job only sees the artifacts of *its own* run. When a run loses a few beats and you re-run
just those, the beats live in two runs and no single `assemble` job can see all 19. `ci/assemble_local.py` joins
whatever you have downloaded:

```powershell
gh run download <run> -D beats          # or -n beat-7 -D beats/beat-7 for one beat
python ci/assemble_local.py --beats beats --out super-saiyan.mp4
```

It checks every beat's frame count against `beats.json` and refuses to join if one is short — a film with a silent
hole is worse than an error. If two runs produced the same beat, the newer file wins.

## Rehearse a beat here first

```powershell
powershell -NoProfile -File ci\rehearse.ps1 -beat 9 -pct 20 -samples 2
```

Runs the same four steps in `dbg\ci\beat9` at throwaway quality. Do this after touching `scene.py`, `seq.py`,
`finish.py` or the workflow — it catches a broken chain for the price of one beat.

## Render

```powershell
gh workflow run render.yml -f pct=40 -f samples=8 -f beats=all
gh run watch
```

`pct` is the resolution: 40 = 432×768 upscaled to 1080×1920, 50 = 540×960, 60 = 648×1152. Higher is slower and the
runner cap is the limit — 50 is the safe ceiling for the longest beats.

A single beat for a look test:

```powershell
gh workflow run render.yml -f beats=7
```

The finished film comes back as the `super-saiyan-final` artifact (1080×1920, narration muxed, 24 fps).

## What is in the repo and why

| Path | Why |
|---|---|
| `scene.py` | the 3D set: sky, ground, one key light, the card plane, the contact blob |
| `saiyan.py` | the character painted in code — hair, aura, ki, faces, poses, 7 forms |
| `seq.py` | paints one beat's cards (+ `timing.json` with the flash values) |
| `timeline.py` | the 1,496-frame cut: 19 beats, camera, lens, roll, the ladder frames |
| `finish.py` | bloom, the white-out on the change frames, the form-name lower third |
| `bloom.py` | the glow pass |
| `ci_plan.py` | prints the job matrix (the plan job reads it) |
| `kitlight.py`, `props_lib.py`, `vec.py`, `rick10.py` | the kit this story is built on |
| `assets/dry_ground_01`, `assets/dl_hdri` | the only two assets the scene reads (~20 MB) |
| `voice/voice.wav` | the narration |

Both asset sets are CC0 from Poly Haven, so a public repo is fine.
