param([Parameter(Mandatory=$true)][string]$IsccPath, [switch]$SkipFreeze)
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$Python = Join-Path $Root '.venv\Scripts\python.exe'
if (-not (Test-Path $Python)) { throw 'Create .venv with Python 3.12 first.' }
if (-not (Test-Path $IsccPath)) { throw 'Inno Setup 6 compiler not found.' }
if (-not (Test-Path 'runtime/llama/llama-server.exe')) { throw 'Run scripts/install-llama.ps1 first.' }
if (-not $SkipFreeze) {
    & $Python -m PyInstaller --noconfirm --clean --onedir --windowed --name GameTranslator --paths . --distpath work/frozen --workpath work/pyinstaller-build --specpath work --collect-submodules scipy._external.array_api_compat.numpy --exclude-module torch --exclude-module tensorflow --exclude-module matplotlib --exclude-module pandas packaging/launcher.py
    if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed.' }
}
$Internal = Join-Path $Root 'work/frozen/GameTranslator/_internal'
& $Python -c "import pathlib,shutil,sys,wasmtime; p=pathlib.Path(wasmtime.__file__).parent/'win32-x86_64'/'_wasmtime.dll'; d=pathlib.Path(sys.argv[1])/'wasmtime'/'win32-x86_64'; d.mkdir(parents=True,exist_ok=True); shutil.copy2(p,d/p.name)" $Internal
if ($LASTEXITCODE -ne 0) { throw 'Wasmtime runtime copy failed.' }
New-Item -ItemType Directory -Force "$Internal/native/peel-listen-1/71mb", "$Internal/native/tiny-models", "$Internal/runtime/llama", "$Internal/licenses", outputs | Out-Null
foreach ($File in @('tinyasr.wasm','tinyasr-relaxed.wasm')) { Copy-Item "native/$File" "$Internal/native/$File" -Force }
foreach ($File in @('en-fa.tzf.gz','silero_vad.onnx.gz')) { Copy-Item "native/tiny-models/$File" "$Internal/native/tiny-models/$File" -Force }
foreach ($File in @('bpe.vocab','low-memory.cfg','silero_vad.onnx','71mb/encoder.int8.onnx','71mb/decoder.int8.onnx','71mb/joiner.int8.onnx','71mb/tokens.txt')) {
    Copy-Item "native/peel-listen-1/$File" "$Internal/native/peel-listen-1/$File" -Force
}
Get-ChildItem runtime/llama -File | Where-Object { $_.Extension -eq '.dll' -or $_.Name -in @('llama-server.exe','LICENSE-LLVM-OpenMP') } | Copy-Item -Destination "$Internal/runtime/llama" -Force
Copy-Item licenses/* "$Internal/licenses" -Recurse -Force
Copy-Item THIRD_PARTY_NOTICES.md,README.md,README.fa.md "$Internal/licenses" -Force
& $Python scripts/collect-notices.py "$Internal/licenses/python-packages"
if ($LASTEXITCODE -ne 0) { throw 'License collection failed.' }
$Report = Join-Path $Root 'work/frozen-self-test.json'
$PreviousPlatform = $env:QT_QPA_PLATFORM
try {
    $env:QT_QPA_PLATFORM = 'offscreen'
    $Exe = Join-Path $Root 'work/frozen/GameTranslator/GameTranslator.exe'
    $Process = Start-Process $Exe -ArgumentList @('--self-test', ('"' + $Report + '"')) -Wait -PassThru -WindowStyle Hidden
    if ($Process.ExitCode -ne 0) { throw "Frozen self-test failed. See $Report" }
} finally {
    $env:QT_QPA_PLATFORM = $PreviousPlatform
}
& $IsccPath packaging/GameTranslator.iss
if ($LASTEXITCODE -ne 0) { throw 'Inno Setup failed.' }
