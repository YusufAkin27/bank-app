# Oyunun tamamını kurar: proje dosyaları, C++ derleme, varlıkların ve haritaların Unreal içinde oluşturulması.
#   Tools\setup.ps1 [-EngineDir D:\UE_5.8] [-Steps textures,materials] [-Maps L_Hospital] [-SkipCompile] [-Force]
param([string]$EngineDir = $env:BS_ENGINE_DIR, [string]$Steps = 'textures,materials,meshes,characters,audio,data,fx,maps,validate', [string]$Maps = '', [switch]$SkipCompile, [switch]$Force)
if (-not (Get-Command Write-Step -ErrorAction SilentlyContinue)) { . (Join-Path $PSScriptRoot 'bs_lib.ps1') }

$project = Join-Path $BsRoot 'BlindSpot.uproject'
Write-Step 'Unreal Engine aranıyor'
$engine = Select-Unreal $EngineDir
if (-not $engine) { exit 1 }
Write-Ok "Unreal Engine $($engine.Full)"
if (-not (Test-SourceFile)) { exit 1 }
Set-EngineAssociation $project $engine

if (-not $SkipCompile) {
    Write-Step 'C++ derleyicisi denetleniyor'
    if (-not (Test-Toolchain)) { exit 1 }
    $log = Join-Path $BsSaved 'compile.log'
    $build = Join-Path $engine.Dir 'Engine/Build/BatchFiles/Build.bat'
    Write-Step 'Visual Studio proje dosyaları oluşturuluyor'
    $ErrorActionPreference = 'Continue'
    & $build -projectfiles "-project=$project" -game -progress *> (Join-Path $BsSaved 'projectfiles.log')
    if ($LASTEXITCODE) { Write-Problem 'Proje dosyaları oluşturulamadı; derlemeyi etkilemez.' } else { Write-Ok 'BlindSpot.sln hazır' }
    Write-Step 'C++ derleniyor (ilk seferde 5-20 dakika)'
    & $build BlindSpotEditor Win64 Development "-Project=$project" -WaitMutex 2>&1 | ForEach-Object { "$_" } | Tee-Object -FilePath $log | ForEach-Object {
        if ($_ -match '^\[\d+/\d+\]') { Write-Host "`r    $($_.Substring(0, [math]::Min(100, $_.Length)).PadRight(100))" -NoNewline }
    }
    $exit = $LASTEXITCODE
    $ErrorActionPreference = 'Stop'
    Write-Host ''
    if ($exit) {
        Write-Failure 'Derleme başarısız. İlk hatalar:'
        Get-Content -LiteralPath $log | Where-Object { $_ -match 'error [A-Z]+\d+|: error|fatal error|^ERROR' } | Select-Object -Unique -First 8 | ForEach-Object { Write-Note $_ }
        exit 1
    }
    Write-Ok 'C++ derlendi'
}

Write-Step 'Unreal içinde varlıklar ve haritalar oluşturuluyor (ilk seferde 20-60 dakika, pencereye dokunmayın)'
$env:BS_FORCE = if ($Force) { '1' } else { '0' }
$report = Invoke-EditorBuild -Engine $engine -Project $project -Steps "$Steps,screenshots" -Maps $Maps -Report 'setup_report.json'
Show-SetupReport $report
try { $null = New-ReferenceSheet } catch { Write-Problem "Karşılaştırma görseli oluşturulamadı: $_" }
if (-not $report -or -not $report.finished) { Write-Failure 'Kurulum tamamlanamadı.'; exit 1 }
$manual = @($report.steps.PSObject.Properties | ForEach-Object { $_.Value.manual } | Where-Object { $_ })
if ($manual.Count) { Write-Step 'Elle yapılacaklar (oyun bunlar olmadan da çalışır)'; foreach ($m in $manual) { Write-Note "- $m" } }
if ($report.errors) { Write-Failure "$($report.errors) hata, $($report.warnings) uyarı. Ayrıntı: $(Join-Path $BsSaved 'setup_report.json')"; exit 1 }
Write-Ok "Kurulum bitti, $($report.warnings) uyarı."
exit 0
