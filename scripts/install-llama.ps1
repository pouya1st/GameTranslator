$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Archive = Join-Path $Root "work\llama-b13869-win-cpu.zip"
$Destination = Join-Path $Root "runtime\llama"
$Url = "https://github.com/ggml-org/llama.cpp/releases/download/b13869/llama-b13869-bin-win-cpu-x64.zip"
$Expected = "6521524fa90c5dc8f7f0f1b03796c944868c9a2064c66a921b48e58be30ad2fa"
New-Item -ItemType Directory -Force (Split-Path -Parent $Archive), $Destination | Out-Null
if (-not (Test-Path $Archive)) { Invoke-WebRequest $Url -OutFile $Archive }
if ((Get-FileHash $Archive -Algorithm SHA256).Hash.ToLower() -ne $Expected) {
    throw "llama.cpp archive SHA256 mismatch."
}
if (Test-Path (Join-Path $Destination "llama-server.exe")) { return }
Expand-Archive $Archive -DestinationPath $Destination
if (-not (Test-Path (Join-Path $Destination "llama-server.exe"))) { throw "llama-server.exe missing" }
