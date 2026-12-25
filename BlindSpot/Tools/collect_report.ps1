# Son çalıştırmanın günlüklerini tek dosyada toplar.
if (-not (Get-Command Write-Step -ErrorAction SilentlyContinue)) { . (Join-Path $PSScriptRoot 'bs_lib.ps1') }
Write-Step 'Rapor hazırlanıyor'
$zip = New-ReportZip
if ($env:OS -eq 'Windows_NT') { Start-Process explorer.exe "/select,`"$zip`"" }
exit 0
