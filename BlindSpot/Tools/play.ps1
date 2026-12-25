# Paketlenmiş oyun varsa onu, yoksa editör üzerinden oyunu başlatır.
param([string]$EngineDir = $env:BS_ENGINE_DIR)
if (-not (Get-Command Write-Step -ErrorAction SilentlyContinue)) { . (Join-Path $PSScriptRoot 'bs_lib.ps1') }
foreach ($c in 'Shipping', 'Development') {
    $exe = Join-Path $BsRoot "Builds/$c/Windows/BlindSpot.exe"
    if (Test-Path -LiteralPath $exe) { $null = Start-Process -FilePath $exe; exit 0 }
}
$engine = Select-Unreal $EngineDir
if (-not $engine) { Start-Sleep -Seconds 20; exit 1 }
if (-not (Test-Path -LiteralPath (Join-Path $BsRoot 'Binaries/Win64')) -or -not (Test-Path -LiteralPath (Join-Path $BsRoot 'Content/BlindSpot/Maps'))) {
    Write-Failure 'Oyun henüz kurulmamış. Önce ONE_CLICK_SETUP.bat dosyasını çalıştırın.'
    Start-Sleep -Seconds 20
    exit 1
}
Write-Note 'Oyun başlatılıyor. İlk açılış birkaç dakika sürebilir.'
$null = Start-Process -FilePath (Join-Path $engine.Dir 'Engine/Binaries/Win64/UnrealEditor.exe') -ArgumentList "`"$(Join-Path $BsRoot 'BlindSpot.uproject')`" -game -fullscreen -ResX=1920 -ResY=1080"
exit 0
