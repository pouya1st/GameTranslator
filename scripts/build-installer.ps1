param([Parameter(Mandatory=$true)][string]$IsccPath, [switch]$SkipFreeze)
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$Python = Join-Path $Root '.venv\Scripts\python.exe'
if (-not (Test-Path $Python)) { throw 'Create .venv with Python 3.12 first.' }
if (-not (Test-Path $IsccPath)) { throw 'Inno Setup 6 compiler not found.' }
if (-not (Test-Path 'runtime/llama/llama-server.exe')) { throw 'Run scripts/install-llama.ps1 first.' }
if (-not $SkipFreeze) {
    & $Python -m PyInstaller --noconfirm --clean --onedir --windowed --name GameTranslator --paths . --distpath work/frozen --workpath work/pyinstaller-build --specpath work --exclude-module scipy --exclude-module sentencepiece --exclude-module ctranslate2 --exclude-module soundfile --exclude-module yaml --exclude-module pytest --exclude-module torch --exclude-module tensorflow --exclude-module matplotlib --exclude-module pandas packaging/launcher.py
    if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed.' }
}
$Internal = Join-Path $Root 'work/frozen/GameTranslator/_internal'
$AppVersion = (& $Python -c "import gametranslator.updates as u; print(u.VERSION)").Trim()
if ($LASTEXITCODE -ne 0 -or -not $AppVersion) { throw 'Could not determine application version.' }
$Version = $env:GAMETRANSLATOR_VERSION
if (-not $Version) { $Version = $AppVersion }
$Version = $Version.Trim()
if ($Version -notmatch '^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?$') { throw "Invalid release version: $Version" }
if ($Version -ne $AppVersion) {
    throw "Release version $Version does not match gametranslator/updates.py VERSION $AppVersion. Update VERSION and the README files before tagging."
}
& $Python -c "import pathlib,shutil,sys,wasmtime; p=pathlib.Path(wasmtime.__file__).parent/'win32-x86_64'/'_wasmtime.dll'; d=pathlib.Path(sys.argv[1])/'wasmtime'/'win32-x86_64'; d.mkdir(parents=True,exist_ok=True); shutil.copy2(p,d/p.name)" $Internal
if ($LASTEXITCODE -ne 0) { throw 'Wasmtime runtime copy failed.' }
New-Item -ItemType Directory -Force "$Internal/native", "$Internal/runtime/llama", "$Internal/licenses", outputs | Out-Null
foreach ($File in @('tinyasr.wasm','tinyasr-relaxed.wasm')) { Copy-Item "native/$File" "$Internal/native/$File" -Force }
Get-ChildItem runtime/llama -File | Where-Object { $_.Extension -eq '.dll' -or $_.Name -in @('llama-server.exe','LICENSE-LLVM-OpenMP') } | Copy-Item -Destination "$Internal/runtime/llama" -Force
Copy-Item licenses/* "$Internal/licenses" -Recurse -Force
Copy-Item LICENSE,THIRD_PARTY_NOTICES.md,README.md,README.fa.md "$Internal/licenses" -Force
& $Python scripts/collect-notices.py "$Internal/licenses/python-packages"
if ($LASTEXITCODE -ne 0) { throw 'License collection failed.' }
$Report = Join-Path $Root 'work/frozen-self-test.json'
$PreviousPlatform = $env:QT_QPA_PLATFORM
$PreviousData = $env:GAMETRANSLATOR_DATA_DIR
try {
    $env:QT_QPA_PLATFORM = 'offscreen'
    $env:GAMETRANSLATOR_DATA_DIR = Join-Path $Root 'work/test-data'
    $Exe = Join-Path $Root 'work/frozen/GameTranslator/GameTranslator.exe'
    $Process = Start-Process $Exe -ArgumentList @('--self-test', ('"' + $Report + '"')) -Wait -PassThru -WindowStyle Hidden
    if ($Process.ExitCode -ne 0) { throw "Frozen self-test failed. See $Report" }
} finally {
    $env:QT_QPA_PLATFORM = $PreviousPlatform
    $env:GAMETRANSLATOR_DATA_DIR = $PreviousData
}
$Models = Get-ChildItem "$Root/work/frozen/GameTranslator" -Recurse -File | Where-Object { $_.Name -match '\.onnx$|\.gguf$|\.tzf\.gz$|\.onnx\.gz$' }
if ($Models) { throw 'Model weights must not be included in release builds.' }
& $IsccPath "/DAppVersion=$Version" packaging/GameTranslator.iss
if ($LASTEXITCODE -ne 0) { throw 'Inno Setup failed.' }
$Portable = Join-Path $Root "work/portable-$Version"
New-Item -ItemType Directory -Force $Portable | Out-Null
Copy-Item "$Root/work/frozen/GameTranslator" $Portable -Recurse -Force
Set-Content -Path "$Portable/GameTranslator/portable.flag" -Value 'Portable mode' -Encoding ascii
Compress-Archive -Path "$Portable/GameTranslator" -DestinationPath "$Root/outputs/GameTranslator-$Version-Windows-x64-Portable.zip" -Force
