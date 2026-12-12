<#
Waits for a render, collects every beat it can find, joins the film, and refuses to hand over a frozen one.

  powershell -NoProfile -ExecutionPolicy Bypass -File finish.ps1                  # newest run
  powershell -NoProfile -ExecutionPolicy Bypass -File finish.ps1 -Run 48959867482 -Also 48956209672

Each beat is its own job, so a re-run of a few beats produces a second run whose artifacts sit beside the first.
This downloads every run you name into beats\ and lets the newest file of each beat win, then joins them. Two
checks stand between a bad film and you: every beat's frame count must match beats.json, and every shot must
actually move (ci/check_motion.py). A frozen shot fails the run instead of being quietly encoded.
#>
param(
    [string]$Run = "",          # the run to wait for; empty means the newest
    [string[]]$Also = @(),      # older runs holding beats this one does not
    [string]$Beats = "beats",
    [string]$Out = "super-saiyan.mp4"
)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

# `-Also 111,222` binds as one comma-joined string, not two ids: split it back into separate runs
$Also = @($Also | ForEach-Object { $_ -split ',' } | Where-Object { $_.Trim() } | ForEach-Object { $_.Trim() })

if (-not $Run) {
    $Run = (gh run list --workflow render.yml --limit 1 --json databaseId --jq '.[0].databaseId' 2>$null)
    if (-not $Run) { throw "no render run found; dispatch one with: gh workflow run render.yml" }
}
Write-Host "waiting for run(s): $(@($Run) + $Also -join ', ')"

# gh run watch dies on one transient API error and this sits for half an hour: poll, and treat "cannot reach the
# API" as "not done yet". Every run named has to finish: a partial run's artifacts are incomplete.
$Runs = @($Run) + $Also
foreach ($r in $Runs) {
    $s = $null
    for ($i = 0; $i -lt 400; $i++) {
        try { $s = gh run view $r --json status,conclusion 2>$null | ConvertFrom-Json } catch { }
        if ($s -and $s.status -eq 'completed') { break }
        Start-Sleep -Seconds 45
    }
    if (-not $s -or $s.status -ne 'completed') { throw "run $r never finished" }
    Write-Host "run $r finished: $($s.conclusion)"
}

New-Item -ItemType Directory -Force -Path $Beats | Out-Null
Remove-Item $Beats -Recurse -Force          # start clean: this script rebuilds the set from the runs you name
New-Item -ItemType Directory -Force -Path $Beats | Out-Null
# gh run download refuses to overwrite an existing file, and every run carries all 19 beats. So each run lands in its
# own scratch folder and beats are copied into beats\ only if that beat has not been taken yet: runs are listed
# newest first, so the newest render of a beat is the one that survives.
foreach ($r in @($Run) + $Also) {
    $tmp = Join-Path "tmp-runs" "$r"
    Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
    Write-Host "collecting artifacts from $r"
    gh run download $r -D $tmp 2>&1 | Where-Object { $_ -match "error" } | Select-Object -First 2
    foreach ($f in Get-ChildItem $tmp -Recurse -Filter "beat_*.mp4") {
        $i = [int](($f.BaseName -split "_")[1])
        $dst = Join-Path $Beats "beat-$i"
        if (Test-Path (Join-Path $dst "beat_$i.mp4")) { continue }
        New-Item -ItemType Directory -Force -Path $dst | Out-Null
        Copy-Item $f.FullName (Join-Path $dst "beat_$i.mp4")
        Write-Host ("  beat {0} from {1}" -f $i, $r)
    }
}

python assemble_local.py --beats $Beats --out $Out --voice voice/voice.wav
if ($LASTEXITCODE -ne 0) { throw "assemble failed: a beat is missing or the wrong length" }

python check_motion.py $Out
if ($LASTEXITCODE -ne 0) { throw "a shot does not move: see the FROZEN rows above" }

$f = Get-Item $Out
Write-Host ""
Write-Host ("DONE  {0}  {1:N1} MB" -f $f.FullName, ($f.Length / 1MB)) -ForegroundColor Green
