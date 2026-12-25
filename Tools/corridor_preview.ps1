# Koridor ön izlemesi: Visual Studio gerekmez. Yalnızca koridorun varlıklarını Preview/BlindSpotPreview.uproject içine kurar.
param([string]$EngineDir = $env:BS_ENGINE_DIR, [string]$Maps = 'L_Test_Corridor|L_Hospital', [switch]$NoOpen)
if (-not (Get-Command Write-Step -ErrorAction SilentlyContinue)) { . (Join-Path $PSScriptRoot 'bs_lib.ps1') }

Write-Host ''
Write-Host '  KÖR NOKTA - koridor ön izlemesi' -ForegroundColor White
Write-Host '  İlk çalıştırma uzun sürer (gölgelendiriciler derlenir), sonrakiler kısadır. Açılan Unreal penceresine dokunmayın.'
$code = 1
try {
    Write-Step '1/5  Unreal Engine aranıyor'
    $engine = Select-Unreal $EngineDir
    if (-not $engine) { throw 'Unreal Engine bulunamadı.' }
    Write-Ok "Unreal Engine $($engine.Full)"
    foreach ($g in Get-GpuInfo) { Write-Note "Ekran kartı: $($g.Name) $(if ($g.MemoryMB) { "($($g.MemoryMB) MB)" })" }
    if (-not (Test-SourceFile)) { throw 'Kaynak dosyalar eksik.' }

    Write-Step '2/5  Ön izleme projesi hazırlanıyor'
    $project = Join-Path $BsRoot 'Preview/BlindSpotPreview.uproject'
    Set-EngineAssociation $project $engine
    Copy-Item -LiteralPath (Join-Path $BsRoot 'Config/DefaultScalability.ini') -Destination (Join-Path $BsRoot 'Preview/Config/DefaultScalability.ini') -Force
    Remove-Item -Path (Join-Path $BsSaved 'Screenshots') -Recurse -Force -ErrorAction SilentlyContinue
    Write-Ok 'Hazır'

    Write-Step '3/5  Dokular, materyaller, modeller ve harita kuruluyor; ekran görüntüleri alınıyor'
    $report = Invoke-EditorBuild -Engine $engine -Project $project -Steps 'textures,materials,meshes,maps,validate,screenshots' -Maps $Maps -OnlyMapAssets $true -Report 'preview_report.json'
    Show-SetupReport $report

    Write-Step '4/5  Referansla karşılaştırma'
    try { $null = New-ReferenceSheet } catch { Write-Problem "Karşılaştırma görseli oluşturulamadı: $_" }
    if ($report -and $report.finished) { $code = 0 } else { Write-Failure 'Ön izleme tamamlanamadı. Rapor dosyası nedenini içerir.' }
} catch {
    Write-Failure "$_"
}

Write-Step '5/5  Rapor dosyası'
try { $null = New-ReportZip } catch { Write-Failure "Rapor oluşturulamadı: $_" }

if ($code -eq 0 -and -not $NoOpen) {
    $map = Get-ChildItem -LiteralPath (Join-Path $BsRoot 'Preview/Content/BlindSpot/Maps') -Recurse -Filter '*.umap' -ErrorAction SilentlyContinue | Sort-Object { $_.Name -notlike 'L_Test*' } | Select-Object -First 1
    if ($map) {
        $env:BS_STEPS = ''; $env:BS_MAPS = ''
        $asset = "/Game/BlindSpot/Maps/$($map.Directory.Name)/$($map.BaseName)"
        $null = Start-Process -FilePath (Join-Path $engine.Dir 'Engine/Binaries/Win64/UnrealEditor.exe') -ArgumentList "`"$project`" $asset"
        Write-Host ''
        Write-Host '    Harita editörde açılıyor. Yürümek için üstteki yeşil Play düğmesine (Alt+P) basın.' -ForegroundColor Green
        Write-Host '    W A S D: yürü   Fare: bak   Shift+F1: fareyi serbest bırak   Esc: çık'
    }
}
exit $code
