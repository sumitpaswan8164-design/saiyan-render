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

if (-not $Run) {
    $Run = (gh run list --workflow render.yml --limit 1 --json databaseId --jq '.[0].databaseId' 2>$null)
    if (-not $Run) { throw "no render run found; dispatch one with: gh workflow run render.yml" }
}
Write-Host "waiting for run $Run..."

# gh run watch dies on one transient API error and this sits for half an hour: poll, and treat "cannot reach the
# API" as "not done yet".
$s = $null
for ($i = 0; $i -lt 400; $i++) {
    try { $s = gh run view $Run --json status,conclusion 2>$null | ConvertFrom-Json } catch { }
    if ($s -and $s.status -eq 'completed') { break }
    Start-Sleep -Seconds 45
}
if (-not $s -or $s.status -ne 'completed') { throw "run $Run never finished" }
Write-Host "run $Run finished: $($s.conclusion)"

New-Item -ItemType Directory -Force -Path $Beats | Out-Null
foreach ($r in @($Run) + $Also) {
    Write-Host "collecting artifacts from $r"
    gh run download $r -D $Beats 2>&1 | Select-Object -Last 2
}

python assemble_local.py --beats $Beats --out $Out --voice voice/voice.wav
if ($LASTEXITCODE -ne 0) { throw "assemble failed: a beat is missing or the wrong length" }

python check_motion.py $Out
if ($LASTEXITCODE -ne 0) { throw "a shot does not move: see the FROZEN rows above" }

$f = Get-Item $Out
Write-Host ""
Write-Host ("DONE  {0}  {1:N1} MB" -f $f.FullName, ($f.Length / 1MB)) -ForegroundColor Green
