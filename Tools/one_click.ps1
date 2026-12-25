# ONE_CLICK_SETUP.bat: denetle, kur, sorun varsa tek bir rapor dosyası hazırla.
if (-not (Get-Command Write-Step -ErrorAction SilentlyContinue)) { . (Join-Path $PSScriptRoot 'bs_lib.ps1') }
[IO.File]::WriteAllText((Join-Path $BsSaved 'run.log'), '')
Write-Host ''
Write-Host '  KÖR NOKTA / BLIND SPOT - kurulum' -ForegroundColor White
Write-Host '  İlk kurulum uzun sürer; bilgisayarı uyku moduna almayın. Pencereyi kapatmayın; yarıda kalırsa bu dosyayı yeniden çalıştırmanız yeterlidir.'
# Betik ayrı bir işlemde çalışır; böylece içindeki "exit" bu pencereyi bitirmez ve rapor her durumda yazılır.
$env:BS_SCRIPT = 'setup.ps1'
$load = '$u=[Text.Encoding]::UTF8; $d=Join-Path $env:BS_ROOT ''Tools''; . ([ScriptBlock]::Create([IO.File]::ReadAllText((Join-Path $d ''bs_lib.ps1''),$u))); & ([ScriptBlock]::Create([IO.File]::ReadAllText((Join-Path $d $env:BS_SCRIPT),$u)))'
$self = (Get-Process -Id $PID).Path
& $self -NoLogo -NoProfile -Command $load
$code = $LASTEXITCODE
$null = New-ReportZip
Write-Host ''
if ($code -eq 0) {
    Write-Host '  KURULUM TAMAM. Oyunu başlatmak için Tools\play.bat dosyasına çift tıklayın.' -ForegroundColor Green
} else {
    Write-Host '  Kurulum tamamlanamadı. Saved\BlindSpot\report_for_claude.zip dosyasını sohbete ekleyin.' -ForegroundColor Yellow
}
exit $code
