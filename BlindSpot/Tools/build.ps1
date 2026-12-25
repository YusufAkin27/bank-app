# Oyunu paketler: Tools\build.ps1 -Config Development | Shipping   ->  Builds\<Config>\Windows\BlindSpot.exe
param([ValidateSet('Development', 'Shipping')][string]$Config = $(if ($env:BS_CONFIG) { $env:BS_CONFIG } else { 'Development' }), [string]$EngineDir = $env:BS_ENGINE_DIR, [switch]$Clean)
if (-not (Get-Command Write-Step -ErrorAction SilentlyContinue)) { . (Join-Path $PSScriptRoot 'bs_lib.ps1') }
$project = Join-Path $BsRoot 'BlindSpot.uproject'
$engine = Select-Unreal $EngineDir
if (-not $engine -or -not (Test-Toolchain)) { exit 1 }
$map = Join-Path $BsRoot 'Content/BlindSpot/Maps/Hospital/L_Hospital.umap'
if (-not (Test-Path -LiteralPath $map)) { Write-Failure 'Haritalar henüz oluşturulmamış. Önce ONE_CLICK_SETUP.bat çalıştırın.'; exit 1 }
Set-EngineAssociation $project $engine
$out = Join-Path $BsRoot "Builds/$Config"
$log = Join-Path $BsSaved 'package.log'
Write-Step "$Config paketi hazırlanıyor (ilk seferde 30-90 dakika)"
$uat = Join-Path $engine.Dir 'Engine/Build/BatchFiles/RunUAT.bat'
$a = @('BuildCookRun', "-project=$project", '-noP4', '-platform=Win64', "-clientconfig=$Config", '-build', '-cook', '-stage', '-pak', '-iostore', '-compressed', '-prereqs',
    '-archive', "-archivedirectory=$out", '-utf8output', '-unattended')
if ($Config -eq 'Shipping') { $a += @('-distribution', '-nodebuginfo') }
if ($Clean) { $a += '-clean' }
$ErrorActionPreference = 'Continue'
& $uat @a 2>&1 | ForEach-Object { "$_" } | Tee-Object -FilePath $log | Where-Object { $_ -match '^(\*{5,}|=+ ).*|Cook: |BUILD (SUCCESSFUL|FAILED)|ExitCode' } | ForEach-Object { Write-Host "    $_" }
$exit = $LASTEXITCODE
$ErrorActionPreference = 'Stop'
if ($exit) {
    Write-Failure 'Paketleme başarısız. İlk hatalar:'
    Get-Content -LiteralPath $log | Where-Object { $_ -match '(?i)\berror\b' -and $_ -notmatch '0 error' } | Select-Object -Unique -First 10 | ForEach-Object { Write-Note $_ }
    $null = New-ReportZip
    exit 1
}
Write-Ok "Oyun hazır: $out"
exit 0
