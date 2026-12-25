# RENDER_4K.bat tarafından çalıştırılır: Blender'ı bulur, .blend dosyalarını 3840x2160 üretir.
# Blender yolu elle verilebilir: BS_BLENDER ortam değişkeni (blender.exe ya da klasörü).
$ErrorActionPreference = 'Stop'

function Get-BlenderCandidate {
    $c = New-Object Collections.ArrayList
    if ($env:BS_BLENDER) { $null = $c.Add($env:BS_BLENDER); $null = $c.Add((Join-Path $env:BS_BLENDER 'blender.exe')) }
    foreach ($p in $env:ProgramFiles, $env:ProgramW6432, ${env:ProgramFiles(x86)}, $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA 'Programs' }) | Where-Object { $_ } | Select-Object -Unique) {
        $d = Join-Path $p 'Blender Foundation'
        if (Test-Path -LiteralPath $d) { Get-ChildItem -LiteralPath $d -Directory | ForEach-Object { $null = $c.Add((Join-Path $_.FullName 'blender.exe')) } }
    }
    # Kurulum kayıtları ve .blend dosya ilişkisi
    foreach ($k in 'HKCU:\Software\Classes\blendfile\shell\open\command', 'HKLM:\SOFTWARE\Classes\blendfile\shell\open\command', 'HKLM:\SOFTWARE\Classes\Blender.blend\shell\open\command') {
        try {
            $v = [string](Get-Item -LiteralPath $k -ErrorAction Stop).GetValue('')
            if ($v -match '"([^"]+?)[\\/][^\\/"]+\.exe"') { $null = $c.Add((Join-Path $Matches[1] 'blender.exe')) }
        } catch { Write-Verbose "$k yok" }
    }
    foreach ($k in 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall', 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall', 'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall') {
        try {
            foreach ($i in Get-ChildItem -LiteralPath $k -ErrorAction Stop) {
                if ([string]$i.GetValue('DisplayName') -like 'Blender*' -and $i.GetValue('InstallLocation')) { $null = $c.Add((Join-Path ([string]$i.GetValue('InstallLocation')).Trim('"') 'blender.exe')) }
            }
        } catch { Write-Verbose "$k yok" }
    }
    # Steam: ana klasör ve ek kitaplıklar
    $steam = @()
    foreach ($k in @('HKCU:\Software\Valve\Steam', 'SteamPath'), @('HKLM:\SOFTWARE\WOW6432Node\Valve\Steam', 'InstallPath')) {
        try { $steam += [string](Get-ItemProperty -LiteralPath $k[0] -ErrorAction Stop).($k[1]) } catch { Write-Verbose 'Steam kaydı yok' }
    }
    if (${env:ProgramFiles(x86)}) { $steam += Join-Path ${env:ProgramFiles(x86)} 'Steam' }
    foreach ($s in $steam | Where-Object { $_ } | Select-Object -Unique) {
        $libs = @($s)
        $vdf = Join-Path $s 'steamapps/libraryfolders.vdf'
        if (Test-Path -LiteralPath $vdf) { $libs += [regex]::Matches([IO.File]::ReadAllText($vdf), '"path"\s+"([^"]+)"') | ForEach-Object { $_.Groups[1].Value -replace '\\\\', '\' } }
        foreach ($l in $libs) { $null = $c.Add((Join-Path $l 'steamapps/common/Blender/blender.exe')) }
    }
    # ZIP olarak indirilen taşınabilir sürüm
    if ($env:USERPROFILE) {
        foreach ($d in 'Downloads', 'Desktop', 'OneDrive/Desktop', 'Documents') {
            $p = Join-Path $env:USERPROFILE $d
            foreach ($q in 'blender*/blender.exe', 'blender*/blender*/blender.exe') { Get-Item -Path (Join-Path ([WildcardPattern]::Escape($p)) $q) -ErrorAction SilentlyContinue | ForEach-Object { $null = $c.Add($_.FullName) } }
        }
    }
    Get-Command blender.exe -CommandType Application -All -ErrorAction SilentlyContinue | ForEach-Object { $null = $c.Add($_.Source) }
    return $c | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -Unique
}

function Select-Blender {
    $found = @()
    foreach ($e in Get-BlenderCandidate) {
        try {
            $t = (& $e --version 2>$null | Out-String)
            if ($t -match 'Blender\s+(\d+)\.(\d+)(?:\.(\d+))?') { $found += [pscustomobject]@{ Exe = $e; Version = [version]"$($Matches[1]).$($Matches[2]).$([int]$Matches[3])" } }
        } catch { Write-Problem "Çalıştırılamadı: $e" }
    }
    $good = @($found | Where-Object { $_.Version.Major -ge 5 } | Sort-Object Version -Descending)
    if ($good.Count) { return $good[0] }
    if ($found.Count) {
        Write-Failure "Yalnızca eski bir Blender bulundu ($(@($found | ForEach-Object { $_.Version }) -join ', ')). Bu dosyalar Blender 5 ister."
    } else {
        Write-Failure 'Blender bu bilgisayarda bulunamadı.'
    }
    Write-Note 'Ücretsiz indirme sayfası: https://www.blender.org/download/'
    Write-Note '"Windows Installer" sürümünü indirip varsayılan ayarlarla kurun, sonra bu dosyayı yeniden çalıştırın.'
    Write-Note 'Blender başka bir klasördeyse komut isteminde önce şunu yazın:  setx BS_BLENDER "D:\Klasor\blender.exe"'
    return $null
}

function Split-Argument([string]$Text) {
    return @([regex]::Matches([string]$Text, '"([^"]*)"|(\S+)') | ForEach-Object { if ($_.Groups[1].Success) { $_.Groups[1].Value } else { $_.Groups[2].Value } })
}

Write-Step 'Blender aranıyor'
$blender = Select-Blender
if (-not $blender) { exit 1 }
Write-Ok "Blender $($blender.Version): $($blender.Exe)"
if ($blender.Version -lt [version]'5.3') { Write-Problem 'Dosyalar Blender 5.3 ile kaydedildi. Bir sorun çıkarsa güncel sürümü kurun: https://www.blender.org/download/' }

$gpu = @(Get-GpuInfo)
if ($gpu.Count) { Write-Note ('Ekran kartı: ' + (@($gpu | ForEach-Object { $_.Name + $(if ($_.MemoryMB) { " ($([math]::Round($_.MemoryMB / 1024)) GB)" }) }) -join ', ')) }
if (-not ($gpu | Where-Object { $_.Name -match 'NVIDIA|RTX|GTX' })) { Write-Problem 'NVIDIA ekran kartı görünmüyor; işlemciyle üretim çok uzun sürebilir.' }

$here = Join-Path $BsRoot 'KorNokta/Scripts'
$opts = @(Split-Argument $env:BS_ARGS)
if (-not $opts.Count) {
    Write-Step 'Ne üretilsin?'
    Write-Note 'Enter = bütün 4K görseller'
    Write-Note 'D     = hızlı deneme (küçük boy, her şey çalışıyor mu diye)'
    Write-Note 'L     = yalnızca listele'
    Write-Note 'ya da görsel numaraları, örnek: 1,19,23'
    $a = ([string](Read-Host '    Seçiminiz')).Trim()
    if ($a -match '^[dD]$') { $opts = @('--scale', '25', '--samples', '64') }
    elseif ($a -match '^[lL]$') { $opts = @('--list') }
    elseif ($a) { $opts = @('--only', ($a -replace '\s+', ',')) }
}
Write-Step 'Üretim başlıyor. Pencereyi kapatmayın; durdurmak için Ctrl+C.'
Write-Note 'Bitmiş görseller atlanır: yarıda kalırsa aynı dosyayı yeniden çalıştırmak yeterli. Unreal ve oyunlar kapalı olsun.'
$ErrorActionPreference = 'Continue'
$run = @('-b', '--factory-startup', '--python-exit-code', '15', '--python', (Join-Path $here 'render_4k.py'), '--') + $opts
& $blender.Exe $run
$code = $LASTEXITCODE
$out = Join-Path $BsRoot 'KorNokta/Renders/4K'
if ($code -eq 0) { Write-Ok "Bitti. Görseller: $out" } else { Write-Failure "Bazı görseller tamamlanamadı (kod $code). Ayrıntı: $(Join-Path $out 'render_log.txt')" }
if ($opts -notcontains '--list' -and (Test-Path -LiteralPath $out) -and -not $env:BS_NOOPEN) { try { Start-Process explorer.exe "`"$out`"" } catch { Write-Verbose 'Explorer yok' } }
exit $code
