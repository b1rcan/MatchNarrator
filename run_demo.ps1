# run_demo.ps1 - Uctan uca demo: olaylar -> anlatim cizelgesi -> TTS -> (hizalama) -> video
# Ornek: powershell -ExecutionPolicy Bypass -File .\run_demo.ps1 -Backend piper -Bas 60 -Bit 180
#        powershell -ExecutionPolicy Bypass -File .\run_demo.ps1 -Backend piper -Etiket v2 -Cikti demo_piper_1_00_3_00_v2.mp4
#        powershell -ExecutionPolicy Bypass -File .\run_demo.ps1 -Backend piper -Etiket hizali -Hizalama anahtar -Pay 0.2
# -Etiket verilirse TUM ara ciktilar ayri adla yazilir (anlatim_zaman_cizelgesi_<etiket>.json, tts_cikti_<backend>_<etiket>/, ...);
# verilmezse eski adlar kullanilir (OLCUM_16 ciktilarinin USTUNE yazar).
param(
    [ValidateSet("chatterbox", "piper")][string]$Backend = "piper",
    [double]$Bas = 60,
    [double]$Bit = 180,
    [ValidateSet("sablon", "korumali")][string]$Mod = "sablon",
    [string]$Model = "gemma3:4b",
    [string]$Gecikme = "",          # bos: spiker_akis varsayilani (v2 -> 0.8, v3 -> V3_GECIKME)
    [string]$Etiket = "",
    [string]$Cikti = "",
    [double]$Tolerans = 0.3,
    [double]$Kuyruk = 3,
    [ValidateSet("baslangic", "anahtar")][string]$Hizalama = "baslangic",
    [double]$Pay = 0.0,
    [ValidateSet("v2", "v3")][string]$Sablon = "v2",
    [string]$GrupZaman = "",        # bos | ilk | son (yalniz v3); bos: spiker_akis varsayilani
    [string]$Olaylar = "",          # bos: olaylar_zengin.json
    [string]$Pencere = "",          # bos: pencere_ozet.json
    [switch]$Nvenc
)
if ($GrupZaman -and @("ilk", "son") -notcontains $GrupZaman) { Write-Host "HATA: -GrupZaman ilk|son olmali" -ForegroundColor Red; exit 1 }
$ErrorActionPreference = "Stop"
$Proje = Split-Path -Parent $MyInvocation.MyCommand.Path
$Py = Join-Path $Proje ".venv\Scripts\python.exe"
$env:PYTHONIOENCODING = "utf-8"
$inv = [System.Globalization.CultureInfo]::InvariantCulture

function Format-Zaman([double]$s) { "{0}_{1:00}" -f [math]::Floor($s / 60), [math]::Floor($s % 60) }
$Aralik = "$(Format-Zaman $Bas)_$(Format-Zaman $Bit)"
$Sonek = ""
if ($Etiket) { $Sonek = "_$Etiket" }
$Cizelge = "anlatim_zaman_cizelgesi$Sonek.json"
$CizelgeTts = "anlatim_zaman_cizelgesi_$Backend$Sonek.json"
$CizelgeHizali = "anlatim_zaman_cizelgesi_$Backend${Sonek}_hizali.json"
$Video = "demo_${Backend}_$Aralik$Sonek.mp4"
if ($Cikti) { $Video = $Cikti }
$BasS = $Bas.ToString($inv); $BitS = $Bit.ToString($inv)
$TolS = $Tolerans.ToString($inv); $KuyS = $Kuyruk.ToString($inv); $PayS = $Pay.ToString($inv)
$Adim = 3
if ($Hizalama -eq "anahtar") { $Adim = 4 }

Push-Location $Proje
try {
    $t0 = Get-Date
    Write-Host "[1/$Adim] spiker_akis.py ($Mod, sablon $Sablon, $BasS-$BitS sn) -> $Cizelge"
    $akisEk = @()
    if ($Gecikme) { $akisEk += @("--gecikme", ([double]::Parse($Gecikme.Replace(",", "."), $inv)).ToString($inv)) }
    if ($GrupZaman) { $akisEk += @("--grup-zaman", $GrupZaman) }
    if ($Olaylar) { $akisEk += @("--olaylar", $Olaylar) }
    if ($Pencere) { $akisEk += @("--pencere", $Pencere) }
    & $Py spiker_akis.py --bas $BasS --bit $BitS --mod $Mod --model $Model --cikti $Cizelge --sablon $Sablon @akisEk
    if ($LASTEXITCODE -ne 0) { throw "spiker_akis.py basarisiz ($LASTEXITCODE)" }

    Write-Host "[2/$Adim] tts_uret.py ($Backend) -> $CizelgeTts"
    $ttsEk = @()
    if ($Etiket) { $ttsEk += @("--etiket", $Etiket) }
    & $Py tts_uret.py --backend $Backend --girdi $Cizelge @ttsEk
    if ($LASTEXITCODE -ne 0) { throw "tts_uret.py basarisiz ($LASTEXITCODE)" }

    $BirlestirGirdi = $CizelgeTts
    if ($Hizalama -eq "anahtar") {
        if (-not (Test-Path (Join-Path $Proje "hizala.py"))) { throw "hizala.py bulunamadi: -Hizalama anahtar icin gerekli" }
        Write-Host "[3/$Adim] hizala.py (anahtar, pay $PayS sn) -> $CizelgeHizali"
        & $Py hizala.py --girdi $CizelgeTts --cikti $CizelgeHizali --hizalama anahtar --pay $PayS
        if ($LASTEXITCODE -ne 0) { throw "hizala.py basarisiz ($LASTEXITCODE)" }
        $BirlestirGirdi = $CizelgeHizali
    }

    Write-Host "[$Adim/$Adim] video_birlestir.py -> $Video (tolerans $TolS sn, kuyruk $KuyS sn)"
    $ek = @()
    if ($Nvenc) { $ek += "--nvenc" }
    & $Py video_birlestir.py --girdi $BirlestirGirdi --video barca_tactical.mp4 --bas $BasS --bit $BitS --cikti $Video --etiket "$Backend$Sonek" --tolerans $TolS --kuyruk $KuyS @ek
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
