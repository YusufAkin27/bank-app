# BLIND SPOT: ortak işlevler. Doğrudan çalıştırılmaz; diğer betikler yükler. Windows PowerShell 5.1 ile uyumlu.
$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false } catch { $null = $_ }
$script:BsRoot = if ($env:BS_ROOT) { [IO.Path]::GetFullPath($env:BS_ROOT).TrimEnd('\', '/') } else { Split-Path -Parent $PSScriptRoot }
$script:BsSaved = Join-Path $BsRoot 'Saved/BlindSpot'
$script:BsAscii = if ($env:ProgramData) { Join-Path $env:ProgramData 'BlindSpot' } else { Join-Path ([IO.Path]::GetTempPath()) 'BlindSpot' }
$script:PreferredEngine = [version]'5.8'
$script:MinimumEngine = [version]'5.6'
$null = New-Item -ItemType Directory -Force -Path $BsSaved

function Write-Step([string]$Text) { Write-Host ''; Write-Host "==> $Text" -ForegroundColor Cyan; Write-RunLog "==> $Text" }
function Write-Ok([string]$Text) { Write-Host "    [TAMAM] $Text" -ForegroundColor Green; Write-RunLog "[OK] $Text" }
function Write-Note([string]$Text) { Write-Host "    $Text"; Write-RunLog "$Text" }
function Write-Problem([string]$Text) { Write-Host "    [UYARI] $Text" -ForegroundColor Yellow; Write-RunLog "[WARN] $Text" }
function Write-Failure([string]$Text) { Write-Host "    [HATA] $Text" -ForegroundColor Red; Write-RunLog "[ERROR] $Text" }

function Write-RunLog([string]$Text) {
    $line = '{0:HH:mm:ss} {1}{2}' -f (Get-Date), $Text, [Environment]::NewLine
    [IO.File]::AppendAllText((Join-Path $BsSaved 'run.log'), $line, (New-Object Text.UTF8Encoding $false))
}

function Read-SharedText([string]$Path) {
    # Unreal log dosyasını açık tutar; paylaşımlı okuma gerekir.
    if (-not (Test-Path -LiteralPath $Path)) { return '' }
    $stream = New-Object IO.FileStream($Path, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]'ReadWrite, Delete')
    try { return (New-Object IO.StreamReader($stream, [Text.Encoding]::UTF8)).ReadToEnd() } finally { $stream.Dispose() }
}

# ------------------------------------------------------------------ Unreal Engine
function Get-EngineInfo([string]$Dir) {
    if (-not $Dir) { return $null }
    $exe = Join-Path $Dir 'Engine/Binaries/Win64/UnrealEditor.exe'
    $build = Join-Path $Dir 'Engine/Build/Build.version'
    if (-not (Test-Path -LiteralPath $exe) -or -not (Test-Path -LiteralPath $build)) { return $null }
    try { $j = [IO.File]::ReadAllText($build) | ConvertFrom-Json } catch { return $null }
    [pscustomobject]@{ Dir = [IO.Path]::GetFullPath($Dir).TrimEnd('\', '/'); Version = [version]"$($j.MajorVersion).$($j.MinorVersion)"; Full = "$($j.MajorVersion).$($j.MinorVersion).$($j.PatchVersion)"; Id = '' }
}

function Get-UnrealInstall {
    $seen = @{}
    $dirs = New-Object Collections.ArrayList
    $dat = if ($env:ProgramData) { Join-Path $env:ProgramData 'Epic/UnrealEngineLauncher/LauncherInstalled.dat' } else { '' }
    if ($dat -and (Test-Path -LiteralPath $dat)) {
        try {
            foreach ($i in ([IO.File]::ReadAllText($dat) | ConvertFrom-Json).InstallationList) { if ($i.AppName -like 'UE_*') { $null = $dirs.Add(@($i.InstallLocation, '')) } }
        } catch { Write-Problem "LauncherInstalled.dat okunamadı: $_" }
    }
    if (Test-Path 'HKLM:\SOFTWARE\EpicGames\Unreal Engine') {
        foreach ($k in Get-ChildItem 'HKLM:\SOFTWARE\EpicGames\Unreal Engine') { $null = $dirs.Add(@((Get-ItemProperty $k.PSPath).InstalledDirectory, '')) }
    }
    if (Test-Path 'HKCU:\Software\Epic Games\Unreal Engine\Builds') {
        # Kaynak koddan derlenmiş motorlar bir kimlikle (GUID) kaydedilir.
        $k = Get-Item 'HKCU:\Software\Epic Games\Unreal Engine\Builds'
        foreach ($n in $k.GetValueNames()) { $null = $dirs.Add(@($k.GetValue($n), $n)) }
    }
    foreach ($d in [IO.DriveInfo]::GetDrives()) {
        if ($d.DriveType -ne [IO.DriveType]::Fixed -or -not $d.IsReady) { continue }
        foreach ($p in 'Program Files/Epic Games', 'Epic Games', 'EpicGames', 'Epic', 'Unreal', 'Games', 'Games/Epic Games', '') {
            $base = Join-Path $d.RootDirectory.FullName $p
            if (Test-Path -LiteralPath $base) {
                foreach ($u in Get-ChildItem -LiteralPath $base -Directory -Filter 'UE_5*' -ErrorAction SilentlyContinue) { $null = $dirs.Add(@($u.FullName, '')) }
            }
        }
    }
    foreach ($e in $dirs) {
        $info = Get-EngineInfo $e[0]
        if ($info -and -not $seen.ContainsKey($info.Dir.ToLowerInvariant())) {
            $seen[$info.Dir.ToLowerInvariant()] = 1
            $info.Id = $e[1]
            $info
        }
    }
}

function Select-Unreal([string]$EngineDir) {
    if ($EngineDir) {
        $one = Get-EngineInfo $EngineDir
        if (-not $one) { Write-Failure "Bu klasörde Unreal Engine yok: $EngineDir"; return $null }
        return $one
    }
    $all = @(Get-UnrealInstall | Where-Object { $_.Version.Major -eq 5 } | Sort-Object Version -Descending)
    foreach ($e in $all) { Write-Note "Bulundu: Unreal Engine $($e.Full)  ($($e.Dir))" }
    $pick = @($all | Where-Object { $_.Version -eq $PreferredEngine }) + $all | Select-Object -First 1
    if (-not $pick) {
        Write-Failure 'Unreal Engine 5 bulunamadı.'
        Write-Note 'Çözüm: Epic Games Launcher > Unreal Engine > Library > Engine Versions (+) > 5.8 > Install.'
        Write-Note 'Kuruluysa klasörünü gösterin. Örnek:  set BS_ENGINE_DIR=D:\Epic Games\UE_5.8   ardından bu dosyayı aynı pencereden çalıştırın.'
        return $null
    }
    if ($pick.Version -ne $PreferredEngine) { Write-Problem "Proje Unreal Engine 5.8 için hazırlandı; $($pick.Full) kullanılacak." }
    if ($pick.Version -lt $MinimumEngine) { Write-Problem '5.6 öncesi sürümlerde hata çıkması beklenir. 5.8 kurmanız önerilir.' }
    return $pick
}

function Set-EngineAssociation([string]$Project, $Engine) {
    $id = if ($Engine.Id) { $Engine.Id } else { "$($Engine.Version)" }
    $text = [IO.File]::ReadAllText($Project)
    $new = [regex]::Replace($text, '("EngineAssociation"\s*:\s*")[^"]*(")', { param($m) $m.Groups[1].Value + $id + $m.Groups[2].Value })
    if ($new -ne $text) {
        [IO.File]::WriteAllText($Project, $new, (New-Object Text.UTF8Encoding $false))
        Write-Note "$(Split-Path -Leaf $Project): motor sürümü $id olarak ayarlandı."
    }
}

function Get-GpuInfo {
    $r = @()
    try {
        foreach ($g in Get-CimInstance Win32_VideoController) { $r += [pscustomobject]@{ Name = $g.Name; Driver = $g.DriverVersion; MemoryMB = 0 } }
        $smi = Get-Command nvidia-smi -ErrorAction SilentlyContinue
        if ($smi) {
            $mem = & $smi.Source --query-gpu=memory.total --format=csv,noheader,nounits 2>$null | Select-Object -First 1
            foreach ($g in $r) { if ($g.Name -match 'NVIDIA') { $g.MemoryMB = [int]"$mem".Trim() } }
        }
    } catch { $null = $_ }
    return $r
}

function Get-VisualStudio {
    $w = if (${env:ProgramFiles(x86)}) { Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio/Installer/vswhere.exe' } else { '' }
    if (-not $w -or -not (Test-Path -LiteralPath $w)) { return $null }
    $need = 'Microsoft.VisualStudio.Component.VC.Tools.x86.x64'
    $with = @(& $w -products '*' -version '[17.0,' -requires $need -sort -utf8 -format json | Out-String | ConvertFrom-Json)
    $any = @(& $w -products '*' -version '[17.0,' -sort -utf8 -format json | Out-String | ConvertFrom-Json)
    $best = @($with | Where-Object { $_ }) + @($any | Where-Object { $_ }) | Select-Object -First 1
    if (-not $best) { return $null }
    $tools = ''
    $msvc = Join-Path $best.installationPath 'VC/Tools/MSVC'
    if (Test-Path -LiteralPath $msvc) { $tools = (Get-ChildItem -LiteralPath $msvc -Directory | Sort-Object { [version]$_.Name } | Select-Object -Last 1).Name }
    [pscustomobject]@{ Name = $best.displayName; Path = $best.installationPath; Version = $best.installationVersion; Msvc = $tools }
}

function Get-WindowsSdk {
    $r = @()
    foreach ($k in 'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows Kits\Installed Roots', 'HKLM:\SOFTWARE\Microsoft\Windows Kits\Installed Roots') {
        if (Test-Path $k) {
            $root = (Get-ItemProperty $k).KitsRoot10
            if ($root -and (Test-Path -LiteralPath (Join-Path $root 'Include'))) {
                $r += Get-ChildItem -LiteralPath (Join-Path $root 'Include') -Directory | Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'um/windows.h') } | ForEach-Object { $_.Name }
            }
        }
    }
    return @($r | Select-Object -Unique | Sort-Object { [version]$_ })
}

function Test-Toolchain {
    # Derleme için gerekenleri denetler; eksikleri tam bileşen adlarıyla yazar.
    $ok = $true
    $vs = Get-VisualStudio
    if (-not $vs -or -not $vs.Msvc) {
        $ok = $false
        Write-Failure $(if ($vs) { "$($vs.Name) kurulu ama C++ derleyicisi eksik." } else { 'Visual Studio 2022 bulunamadı.' })
        Write-Note 'Kurulacaklar (ücretsiz Community sürümü yeterli): https://visualstudio.microsoft.com/tr/downloads/'
        Write-Note '  Visual Studio Installer > Değiştir (Modify) > İş yükleri (Workloads):'
        Write-Note '    [x] C++ ile oyun geliştirme        (Game development with C++)'
        Write-Note '    [x] C++ ile masaüstü geliştirme    (Desktop development with C++)'
        Write-Note '  Sağdaki ayrıntı listesinde şunlar işaretli olsun:'
        Write-Note '    [x] MSVC v143 - VS 2022 C++ x64/x86 build tools (en yeni)'
        Write-Note '    [x] Windows 11 SDK (10.0.22621 veya üstü)'
        Write-Note '    [x] .NET Framework 4.8 SDK ya da .NET 8 geliştirme araçları'
    } else { Write-Ok "$($vs.Name) $($vs.Version), MSVC $($vs.Msvc)" }
    $sdk = @(Get-WindowsSdk)
    if (-not $sdk.Count) { $ok = $false; Write-Failure 'Windows SDK yok. Visual Studio Installer > Tek tek bileşenler > Windows 11 SDK (10.0.22621 veya üstü)' }
    else { Write-Ok "Windows SDK $($sdk[-1])" }
    return $ok
}

function Test-SourceFile {
    # Depo ZIP olarak ya da Git LFS olmadan indirildiyse büyük dosyalar 130 baytlık işaretçilerdir.
    $bad = 0
    foreach ($d in 'SourceArt/Textures', 'SourceArt/Meshes') {
        $p = Join-Path $BsRoot $d
        if (Test-Path -LiteralPath $p) {
            foreach ($f in Get-ChildItem -LiteralPath $p -Recurse -File -Include *.png, *.fbx | Where-Object { $_.Length -lt 200 }) {
                if ([IO.File]::ReadAllText($f.FullName).StartsWith('version https://git-lfs')) { $bad++ }
            }
        }
    }
    if ($bad) { Write-Failure "$bad dosya indirilmemiş (Git LFS işaretçisi). Depo klasöründe şu komutu çalıştırın:  git lfs install  ve  git lfs pull"; return $false }
    if ($BsRoot.Length -gt 110) { Write-Problem "Klasör yolu uzun ($($BsRoot.Length) karakter). Dosya kaydetme hatası çıkarsa depoyu C:\BlindSpot gibi kısa bir yere taşıyın." }
    return $true
}

# ------------------------------------------------------------------ editör içinde Python
function Write-Launcher {
    # Unreal komut satırı boşluk ve Türkçe karakter içeren betik yollarında sorun çıkarır: sabit, ASCII bir başlatıcı kullanılır.
    $null = New-Item -ItemType Directory -Force -Path $BsAscii
    $code = @'
import os, sys, traceback
tools = os.environ["BS_TOOLS"]
if tools not in sys.path:
    sys.path.insert(0, tools)
try:
    import bs_setup
    bs_setup.main([])
except BaseException:
    text = traceback.format_exc()
    with open(os.path.join(os.environ["BS_SAVED"], "launch_error.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    import unreal
    unreal.log_error("[BlindSpot] " + text)
    unreal.SystemLibrary.quit_editor()
'@
    $file = Join-Path $BsAscii 'bs_launch.py'
    [IO.File]::WriteAllText($file, $code, (New-Object Text.ASCIIEncoding))
    return $file.Replace('\', '/')
}

function Read-SetupReport([string]$Name) {
    $p = Join-Path $BsSaved $Name
    if (-not (Test-Path -LiteralPath $p)) { return $null }
    try { return [IO.File]::ReadAllText($p) | ConvertFrom-Json } catch { return $null }
}

function Invoke-EditorBuild {
    # Editörü açar, adımları çalıştırır, kapanmasını bekler. Editör çökerse kaldığı yerden yeniden dener.
    param($Engine, [string]$Project, [string]$Steps, [string]$Maps = '', [bool]$OnlyMapAssets = $false, [string]$Report, [int]$Attempts = 3, [int]$StallMinutes = 50)
    $launcher = Write-Launcher
    $env:BS_TOOLS = Join-Path $BsRoot 'Tools/Editor'
    $env:BS_SAVED = $BsSaved
    $env:BS_REPORT = $Report
    $env:BS_STEPS = $Steps
    $env:BS_MAPS = $Maps
    $env:BS_ONLY_MAP_ASSETS = if ($OnlyMapAssets) { '1' } else { '0' }
    $reportFile = Join-Path $BsSaved $Report
    $exe = Join-Path $Engine.Dir 'Engine/Binaries/Win64/UnrealEditor.exe'
    $log = Join-Path (Split-Path -Parent $Project) "Saved/Logs/$([IO.Path]::GetFileNameWithoutExtension($Project)).log"
    for ($n = 1; $n -le $Attempts; $n++) {
        Remove-Item -LiteralPath $reportFile, (Join-Path $BsSaved 'launch_error.txt') -ErrorAction SilentlyContinue
        $started = Get-Date
        $arguments = "`"$Project`" -ExecCmds=`"py $launcher`" -unattended -nosplash -NoSound"
        $proc = Start-Process -FilePath $exe -ArgumentList $arguments -PassThru
        $last = ''
        while (-not $proc.WaitForExit(5000)) {
            $r = Read-SetupReport $Report
            if ($r) {
                $names = @($r.steps.PSObject.Properties.Name)
                if ($names.Count -and $names[-1] -ne $last) { $last = $names[-1]; Write-Note ("{0:HH:mm}  tamamlanan adım: {1}" -f (Get-Date), $last) }
            }
            $stamps = @($started) + @($log, $reportFile | Where-Object { Test-Path -LiteralPath $_ } | ForEach-Object { (Get-Item -LiteralPath $_).LastWriteTime })
            if (((Get-Date) - ($stamps | Sort-Object | Select-Object -Last 1)).TotalMinutes -gt $StallMinutes) {
                Write-Problem "Editör $StallMinutes dakikadır yanıt vermiyor, kapatılıyor."
                Stop-Process -Id $proc.Id -Force
                break
            }
        }
        $r = Read-SetupReport $Report
        if ($r -and $r.finished) { return $r }
        $why = Join-Path $BsSaved 'launch_error.txt'
        if (Test-Path -LiteralPath $why) { Write-Failure ("Python hatası: " + (([IO.File]::ReadAllText($why)).Trim() -split "`n")[-1]); return $r }
        if ($n -lt $Attempts) { Write-Problem "Editör işi bitirmeden kapandı; kaldığı yerden devam ediliyor ($($n + 1)/$Attempts)." }
    }
    return (Read-SetupReport $Report)
}

function Show-SetupReport($Report) {
    if (-not $Report) { Write-Failure 'Editör hiç rapor yazmadı.'; return }
    foreach ($s in $Report.steps.PSObject.Properties) {
        $c = @($s.Value.counts.PSObject.Properties | ForEach-Object { "$($_.Name): $($_.Value)" }) -join ', '
        if ($s.Value.ok) { Write-Ok "$($s.Name)  $c" } else { Write-Failure "$($s.Name)  $c" }
        foreach ($e in @($s.Value.errors) | Select-Object -First 5) { Write-Note "  - $((("$e") -split "`n")[0])" }
        if (@($s.Value.errors).Count -gt 5) { Write-Note "  ... toplam $(@($s.Value.errors).Count) hata" }
    }
}

# ------------------------------------------------------------------ rapor
function Protect-Text([string]$Text) {
    # Kullanıcı adı, bilgisayar adı ve profil yolu rapora girmez.
    if (-not $Text) { return '' }
    foreach ($p in $env:USERPROFILE, $env:OneDrive | Where-Object { $_ }) {
        foreach ($v in $p, $p.Replace('\', '/'), $p.Replace('\', '\\')) { $Text = [regex]::Replace($Text, [regex]::Escape($v), '%USERPROFILE%', 'IgnoreCase') }
    }
    $Text = [regex]::Replace($Text, '(?i)([A-Z]:(?:\\\\|\\|/)Users(?:\\\\|\\|/))[^\\/"''<>|\r\n]+', '$1USER')
    foreach ($w in @($env:USERNAME, $env:COMPUTERNAME, $env:USERDOMAIN) | Where-Object { $_ -and $_.Length -ge 3 } | Select-Object -Unique) {
        $Text = [regex]::Replace($Text, '(?<![\p{L}\p{N}])' + [regex]::Escape($w) + '(?![\p{L}\p{N}])', 'USER', 'IgnoreCase')
    }
    $Text = [regex]::Replace($Text, '(?im)^.*\b(LoginId|EpicAccountId|MachineId|DeviceId|SessionId|UserDomainName|ComputerName)\b.*$', '[removed]')
    return [regex]::Replace($Text, '[\w.+-]+@[\w-]+\.[\w.]+', '[mail]')
}

function Get-LogExtract([string]$Path, [int]$Tail = 600) {
    $lines = (Read-SharedText $Path) -split "`r?`n"
    $bad = @($lines | Where-Object { $_ -match '(?i)\berror\b|fatal|Assertion|Unhandled|LogBlueprint: Warning|MapCheck|Failed to compile' -and $_ -notmatch '(?i)\b0 error' } | Select-Object -Unique -First 150)
    return (@('### first errors') + $bad + @('', "### last $Tail lines") + @($lines | Select-Object -Last $Tail)) -join "`r`n"
}

function New-ReportZip {
    $tmp = Join-Path $BsSaved '_report'
    Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue
    $null = New-Item -ItemType Directory -Force -Path $tmp
    $put = { param($Name, $Text) [IO.File]::WriteAllText((Join-Path $tmp $Name), (Protect-Text $Text), (New-Object Text.UTF8Encoding $false)) }
    $sys = New-Object Collections.ArrayList
    try {
        $null = $sys.Add("date: $(Get-Date -Format s)")
        $null = $sys.Add("windows: $([Environment]::OSVersion.Version)  powershell: $($PSVersionTable.PSVersion)")
        foreach ($e in Get-UnrealInstall) { $null = $sys.Add("engine: $($e.Full)  $($e.Dir)") }
        foreach ($g in Get-GpuInfo) { $null = $sys.Add("gpu: $($g.Name)  driver $($g.Driver)  $($g.MemoryMB) MB") }
        $os = Get-CimInstance Win32_OperatingSystem
        $null = $sys.Add("memory: $([math]::Round($os.TotalVisibleMemorySize / 1MB)) GB, free $([math]::Round($os.FreePhysicalMemory / 1MB)) GB")
        $null = $sys.Add("cpu: $((Get-CimInstance Win32_Processor | Select-Object -First 1).Name), $([Environment]::ProcessorCount) threads")
        $null = $sys.Add("free disk: $([math]::Round((New-Object IO.DriveInfo([IO.Path]::GetPathRoot($BsRoot))).AvailableFreeSpace / 1GB)) GB, path length $($BsRoot.Length)")
        $git = Get-Command git -ErrorAction SilentlyContinue
        if ($git) { $null = $sys.Add("commit: $(& $git.Source -C $BsRoot rev-parse --short HEAD 2>$null)") }
    } catch { $null = $sys.Add("system info incomplete: $_") }
    & $put 'system.txt' ($sys -join "`r`n")
    foreach ($f in 'run.log', 'setup_report.json', 'preview_report.json', 'screenshots_report.json', 'launch_error.txt', 'tests.txt') {
        $p = Join-Path $BsSaved $f
        if (Test-Path -LiteralPath $p) { & $put $f (Read-SharedText $p) }
    }
    foreach ($f in 'compile.log', 'package.log') {
        $p = Join-Path $BsSaved $f
        if (Test-Path -LiteralPath $p) { & $put $f (Get-LogExtract $p 300) }
    }
    foreach ($p in 'Saved/Logs/BlindSpot.log', 'Preview/Saved/Logs/BlindSpotPreview.log') {
        $q = Join-Path $BsRoot $p
        if (Test-Path -LiteralPath $q) { & $put (Split-Path -Leaf $q) (Get-LogExtract $q) }
    }
    foreach ($d in 'Saved/Crashes', 'Preview/Saved/Crashes') {
        $q = Join-Path $BsRoot $d
        if (Test-Path -LiteralPath $q) {
            $c = Get-ChildItem -LiteralPath $q -Directory | Sort-Object LastWriteTime | Select-Object -Last 1
            $x = if ($c) { Join-Path $c.FullName 'CrashContext.runtime-xml' }
            if ($x -and (Test-Path -LiteralPath $x)) {
                $t = Read-SharedText $x
                $m = [regex]::Matches($t, '(?s)<(ErrorMessage|CallStack|PCallStack|EngineVersion)>.*?</\1>')
                & $put 'crash.txt' (@($m | ForEach-Object { $_.Value }) -join "`r`n")
            }
        }
    }
    $shots = Join-Path $BsSaved 'Screenshots'
    if (Test-Path -LiteralPath $shots) { Copy-Item -LiteralPath $shots -Destination $tmp -Recurse }
    $zip = Join-Path $BsSaved 'report_for_claude.zip'
    Remove-Item -LiteralPath $zip -Force -ErrorAction SilentlyContinue
    # Compress-Archive bir betik modülüdür; kısıtlı yürütme ilkesinde yüklenmez, bu yüzden .NET kullanılır.
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [IO.Compression.ZipFile]::CreateFromDirectory($tmp, $zip)
    Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue
    Write-Host ''
    Write-Host "    Rapor hazır: $zip" -ForegroundColor Cyan
    Write-Host '    Bu dosyayı sohbete ekleyin. Kullanıcı adınız ve profil yolunuz metinlerden silindi.'
    return $zip
}

# ------------------------------------------------------------------ referans karşılaştırması
function New-ReferenceSheet {
    # Ekran görüntüsünü ana referansla yan yana koyar. Ayrıntılı ölçüm: Tools/Editor/compare_reference.py
    $shots = Join-Path $BsSaved 'Screenshots'
    $refs = Join-Path $BsRoot 'SourceArt/References'
    if (-not (Test-Path -LiteralPath $shots) -or -not (Test-Path -LiteralPath $refs)) { return @() }
    Add-Type -AssemblyName System.Drawing
    $out = Join-Path $shots 'Compare'
    $null = New-Item -ItemType Directory -Force -Path $out
    foreach ($s in Get-ChildItem -LiteralPath $shots -Filter '*.png' -File) {
        if ($s.BaseName -notmatch 'REF(\d+)$') { continue }
        $n = $Matches[1]
        $ref = Get-ChildItem -LiteralPath $refs -File | Where-Object { $_.Name -match "^REF${n}_" -and $_.Extension -match '^\.(png|jpe?g)$' -and $_.Name -notmatch '_plan_|_clay|_top_low|_mask' } |
            Sort-Object { $_.BaseName.Length }, Name | Select-Object -First 1
        if (-not $ref) { Write-Problem "REF$n için referans görsel yok."; continue }
        $w = 1280; $h = 720
        $sheet = New-Object Drawing.Bitmap ($w * 2 + 8), $h
        $g = [Drawing.Graphics]::FromImage($sheet)
        $g.InterpolationMode = 'HighQualityBicubic'
        $x = 0
        foreach ($f in $ref.FullName, $s.FullName) {
            $im = [Drawing.Image]::FromFile($f)
            $cw = [math]::Min($im.Width, $im.Height * 16 / 9); $ch = $cw * 9 / 16
            $src = New-Object Drawing.RectangleF (($im.Width - $cw) / 2), (($im.Height - $ch) / 2), $cw, $ch
            $dst = New-Object Drawing.RectangleF $x, 0, $w, $h
            $g.DrawImage($im, $dst, $src, [Drawing.GraphicsUnit]::Pixel)
            $im.Dispose()
            $x += $w + 8
        }
        $file = Join-Path $out "REF$($n)_$($s.BaseName).png"
        $sheet.Save($file, [Drawing.Imaging.ImageFormat]::Png)
        $g.Dispose(); $sheet.Dispose()
        Write-Ok "Karşılaştırma: $file"
        $file
    }
}
