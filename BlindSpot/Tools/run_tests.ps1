# Motor gerektirmeyen mantık testleri (Tools/Tests) ve varsa Unreal otomasyon testleri. Sonuç: Saved/BlindSpot/tests.txt
param([string]$EngineDir = $env:BS_ENGINE_DIR, [switch]$Editor)
if (-not (Get-Command Write-Step -ErrorAction SilentlyContinue)) { . (Join-Path $PSScriptRoot 'bs_lib.ps1') }
$vs = Get-VisualStudio
if (-not $vs -or -not $vs.Msvc) { $null = Test-Toolchain; exit 1 }
$failed = 0
$out = Join-Path $BsAscii 'tests'
$null = New-Item -ItemType Directory -Force -Path $out
$result = Join-Path $BsSaved 'tests.txt'
[IO.File]::WriteAllText($result, '')
Write-Step 'Mantık testleri'
$vars = Join-Path $vs.Path 'VC/Auxiliary/Build/vcvars64.bat'
foreach ($t in Get-ChildItem -LiteralPath (Join-Path $BsRoot 'Tools/Tests') -Filter 'test_*.cpp') {
    # vcvars64 yalnızca kendi cmd oturumunda geçerlidir; komut küçük bir .bat dosyasıyla çalışır.
    $exe = Join-Path $out "$($t.BaseName).exe"
    $env:BS_TEST_SRC = $t.FullName; $env:BS_TEST_INC = Join-Path $BsRoot 'Source/BlindSpot'; $env:BS_TEST_EXE = $exe; $env:BS_TEST_OBJ = Join-Path $out "$($t.BaseName).obj"; $env:BS_VCVARS = $vars
    $run = Join-Path $out 'run.bat'
    [IO.File]::WriteAllText($run, "@echo off`r`nchcp 65001 >nul`r`ncall `"%BS_VCVARS%`" >nul`r`ncl /nologo /std:c++20 /utf-8 /EHsc /W4 /I `"%BS_TEST_INC%`" `"%BS_TEST_SRC%`" /Fe`"%BS_TEST_EXE%`" /Fo`"%BS_TEST_OBJ%`" || exit /b 1`r`n`"%BS_TEST_EXE%`"`r`n")
    $ErrorActionPreference = 'Continue'
    $text = & cmd.exe /d /c "`"$run`"" 2>&1 | Out-String
    $exit = $LASTEXITCODE
    $ErrorActionPreference = 'Stop'
    [IO.File]::AppendAllText($result, "=== $($t.Name) exit $exit`r`n$text`r`n")
    if ($exit) { $failed++; Write-Failure "$($t.Name)"; Write-Note $text } else { Write-Ok "$($t.Name)  $(($text.Trim() -split "`n")[-1])" }
}
if ($Editor) {
    Write-Step 'Unreal otomasyon testleri (BlindSpot.*)'
    $engine = Select-Unreal $EngineDir
    if (-not $engine) { exit 1 }
    $cmd = Join-Path $engine.Dir 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
    $log = Join-Path $BsSaved 'automation.log'
    & $cmd (Join-Path $BsRoot 'BlindSpot.uproject') '-ExecCmds=Automation RunTests BlindSpot; Quit' -unattended -nullrhi -nosplash -nosound "-abslog=$log" | Out-Null
    $t = Read-SharedText $log
    $bad = [regex]::Matches($t, 'Result=\{(Fail|Failed)\}').Count
    $good = [regex]::Matches($t, 'Result=\{(Success|Passed)\}').Count
    [IO.File]::AppendAllText($result, "=== automation: $good ok, $bad failed`r`n")
    if ($bad) { $failed += $bad; Write-Failure "$bad test başarısız" } elseif ($good) { Write-Ok "$good test geçti" } else { Write-Problem 'BlindSpot adıyla başlayan otomasyon testi bulunamadı.' }
}
if ($failed) { exit 1 }
exit 0
