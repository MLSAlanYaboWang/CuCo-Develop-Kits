[CmdletBinding()]
param(
    [string]$KernelRoot = ""
)

$ErrorActionPreference = "Stop"
$KitRoot = Split-Path -Parent $PSScriptRoot

if ([string]::IsNullOrWhiteSpace($KernelRoot)) {
    if (-not [string]::IsNullOrWhiteSpace($env:CUKERNEL_ROOT)) {
        $KernelRoot = $env:CUKERNEL_ROOT
    } else {
        $KernelRoot = Join-Path $KitRoot "..\CuKernel"
    }
}
$KernelRoot = [System.IO.Path]::GetFullPath($KernelRoot)
$env:CUKERNEL_ROOT = $KernelRoot

$pathEntries = @(
    (Join-Path $KitRoot "env"),
    (Join-Path $KitRoot "toolchain")
)
$currentPath = $env:PATH
$env:PATH = ($pathEntries -join ";") + ";" + $currentPath

$toolsPath = Join-Path $KernelRoot "tools"
if ([string]::IsNullOrWhiteSpace($env:PYTHONPATH)) {
    $env:PYTHONPATH = $toolsPath
} else {
    $env:PYTHONPATH = $toolsPath + ";" + $env:PYTHONPATH
}

Write-Host "CuCo environment active."
Write-Host "  CUKERNEL_ROOT=$KernelRoot"
Write-Host "  PATH includes env and toolchain"
Write-Host "  PYTHONPATH includes $toolsPath"
