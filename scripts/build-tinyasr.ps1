param([string]$Revision = "main")
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Source = Join-Path $Root "work\tinyasr-source"
if (-not (Get-Command cargo -ErrorAction SilentlyContinue)) {
    throw "Cargo is required. Install Rust and a Windows linker before building. See README.md."
}
if (-not (Test-Path $Source)) {
    git clone --filter=blob:none --sparse --no-checkout https://github.com/dkaraush/tinyasr.git $Source
    if ($LASTEXITCODE -ne 0) { throw "Clone failed" }
    git -C $Source sparse-checkout set src include
    if ($LASTEXITCODE -ne 0) { throw "Sparse checkout failed" }
    git -C $Source checkout $Revision
    if ($LASTEXITCODE -ne 0) { throw "Checkout failed" }
}
Push-Location $Source
try {
    cargo rustc --release --lib --features c-api -- --crate-type cdylib
    if ($LASTEXITCODE -ne 0) { throw "TinyASR build failed" }
    $Dll = Join-Path $Source "target\release\tinyasr.dll"
    if (-not (Test-Path $Dll)) { throw "Expected DLL was not produced: $Dll" }
    $Native = Join-Path $Root "native"
    New-Item -ItemType Directory -Force $Native | Out-Null
    Copy-Item $Dll (Join-Path $Native "tinyasr.dll")
    git rev-parse HEAD | Set-Content (Join-Path $Native "tinyasr-revision.txt")
} finally { Pop-Location }
