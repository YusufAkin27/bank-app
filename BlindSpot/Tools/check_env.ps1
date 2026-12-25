# Bilgisayarı denetler, hiçbir şeyi değiştirmez. Çıkış kodu: 0 hazır, 1 eksik var.
param([string]$EngineDir = $env:BS_ENGINE_DIR)
if (-not (Get-Command Write-Step -ErrorAction SilentlyContinue)) { . (Join-Path $PSScriptRoot 'bs_lib.ps1') }
$ok = $true
Write-Step 'Unreal Engine'
$engine = Select-Unreal $EngineDir
if ($engine) { Write-Ok "Kullanılacak: Unreal Engine $($engine.Full)" } else { $ok = $false }
Write-Step 'C++ derleyicisi'
if (-not (Test-Toolchain)) { $ok = $false }
Write-Step 'Disk, bellek, ekran kartı'
$free = [math]::Round((New-Object IO.DriveInfo([IO.Path]::GetPathRoot($BsRoot))).AvailableFreeSpace / 1GB)
if ($free -lt 40) { Write-Problem "Diskte $free GB boş; en az 40 GB önerilir." } else { Write-Ok "$free GB boş alan" }
try {
    $ram = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB)
    if ($ram -lt 16) { Write-Problem "$ram GB bellek; derleme için 16 GB, tercihen 32 GB gerekir." } else { Write-Ok "$ram GB bellek" }
} catch { $null = $_ }
foreach ($g in Get-GpuInfo) { Write-Ok "$($g.Name), sürücü $($g.Driver) $(if ($g.MemoryMB) { "$($g.MemoryMB) MB" })" }
Write-Step 'Kaynak dosyalar'
if (Test-SourceFile) { Write-Ok 'Dokular ve modeller indirilmiş' } else { $ok = $false }
$attributes = Join-Path $BsRoot '.gitattributes'
if ((Get-Command git -ErrorAction SilentlyContinue) -and (Test-Path -LiteralPath $attributes) -and ([IO.File]::ReadAllText($attributes) -match 'filter=lfs')) {
    $v = & git lfs version 2>$null
    if ($v) { Write-Ok "$v" } else { Write-Problem 'Git LFS kurulu değil. Unreal dosyalarını depoya göndermek için gerekir: https://git-lfs.com' }
}
Write-Host ''
if ($ok) { Write-Host '  Bilgisayar hazır.' -ForegroundColor Green; exit 0 }
Write-Host '  Yukarıdaki [HATA] satırlarını tamamlayıp yeniden deneyin. Yalnızca görselleri görmek için CORRIDOR_PREVIEW.bat yeterlidir (Visual Studio istemez).' -ForegroundColor Yellow
exit 1
