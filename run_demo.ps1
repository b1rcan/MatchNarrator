# run_demo.ps1 - Uctan uca demo: olaylar -> anlatim cizelgesi -> TTS -> video
# Ornek: powershell -ExecutionPolicy Bypass -File .\run_demo.ps1 -Backend piper -Bas 60 -Bit 180
#        powershell -ExecutionPolicy Bypass -File .\run_demo.ps1 -Backend chatterbox -Mod korumali -Model gemma3:4b
param(
    [ValidateSet("chatterbox", "piper")][string]$Backend = "piper",
    [double]$Bas = 60,
    [double]$Bit = 180,
    [ValidateSet("sablon", "korumali")][string]$Mod = "sablon",
    [string]$Model = "gemma3:4b",
    [double]$Gecikme = 0.8,
    [switch]$Nvenc
)
$ErrorActionPreference = "Stop"
$Proje = Split-Path -Parent $MyInvocation.MyCommand.Path
$Py = Join-Path $Proje ".venv\Scripts\python.exe"
$env:PYTHONIOENCODING = "utf-8"
$inv = [System.Globalization.CultureInfo]::InvariantCulture

function Format-Zaman([double]$s) { "{0}_{1:00}" -f [math]::Floor($s / 60), [math]::Floor($s % 60) }
$Etiket = "$(Format-Zaman $Bas)_$(Format-Zaman $Bit)"
$Cizelge = "anlatim_zaman_cizelgesi.json"
$CizelgeTts = "anlatim_zaman_cizelgesi_$Backend.json"
$Video = "demo_${Backend}_$Etiket.mp4"
$BasS = $Bas.ToString($inv); $BitS = $Bit.ToString($inv); $GecS = $Gecikme.ToString($inv)

Push-Location $Proje
try {
    $t0 = Get-Date
    Write-Host "[1/3] spiker_akis.py ($Mod, $BasS-$BitS sn)"
    & $Py spiker_akis.py --bas $BasS --bit $BitS --mod $Mod --model $Model --gecikme $GecS --cikti $Cizelge
    if ($LASTEXITCODE -ne 0) { throw "spiker_akis.py basarisiz ($LASTEXITCODE)" }

    Write-Host "[2/3] tts_uret.py ($Backend)"
    & $Py tts_uret.py --backend $Backend --girdi $Cizelge
    if ($LASTEXITCODE -ne 0) { throw "tts_uret.py basarisiz ($LASTEXITCODE)" }

    Write-Host "[3/3] video_birlestir.py -> $Video"
    $ek = @()
    if ($Nvenc) { $ek += "--nvenc" }
    & $Py video_birlestir.py --girdi $CizelgeTts --video barca_tactical.mp4 --bas $BasS --bit $BitS --cikti $Video --etiket $Backend @ek
    if ($LASTEXITCODE -ne 0) { throw "video_birlestir.py basarisiz ($LASTEXITCODE)" }

    Write-Host ("BITTI: {0} ({1:N1} sn)" -f $Video, ((Get-Date) - $t0).TotalSeconds)
}
catch {
    Write-Host "HATA: $_" -ForegroundColor Red
    exit 1
}
finally {
    Pop-Location
}
