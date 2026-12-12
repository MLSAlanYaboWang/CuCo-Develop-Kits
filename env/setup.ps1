[CmdletBinding()]
param(
    [string]$KernelRoot = "",
    [switch]$Quiet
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

if (-not $Quiet) {
    Write-Host "CuCo development environment"
    Write-Host "  kit root:      $KitRoot"
    Write-Host "  CUKERNEL_ROOT: $KernelRoot"
}

if (-not (Test-Path -LiteralPath (Join-Path $KernelRoot "build.py") -PathType Leaf)) {
    Write-Host "  warning: CuKernel build.py was not found under CUKERNEL_ROOT." -ForegroundColor Yellow
}

$checks = @(
    [pscustomobject]@{ Name = "python"; Commands = @("python", "python3", "py"); Paths = @() },
    [pscustomobject]@{ Name = "clang"; Commands = @("clang++", "clang"); Paths = @() },
    [pscustomobject]@{ Name = "lld"; Commands = @("ld.lld", "lld"); Paths = @() },
    [pscustomobject]@{
        Name = "nasm"
        Commands = @("nasm")
        Paths = @((Join-Path $KernelRoot "tools\vendor\NASM\nasm.exe"))
    },
    [pscustomobject]@{
        Name = "qemu"
        Commands = @("qemu-system-x86_64", "qemu-system-aarch64")
        Paths = @(
            (Join-Path $KernelRoot "tools\vendor\QEMU\qemu-system-x86_64.exe"),
            (Join-Path $KernelRoot "tools\vendor\QEMU\qemu-aarch64\qemu-system-aarch64.exe"),
            (Join-Path $KernelRoot "tools\vendor\QEMU\qemu-system-aarch64.exe")
        )
    }
)

$missing = New-Object System.Collections.Generic.List[string]
foreach ($check in $checks) {
    $found = $null
    foreach ($candidate in $check.Commands) {
        $command = Get-Command $candidate -ErrorAction SilentlyContinue
        if ($null -ne $command) {
            $found = $candidate
            break
        }
    }
    if ($null -eq $found) {
        foreach ($candidate in $check.Paths) {
            if (Test-Path -LiteralPath $candidate -PathType Leaf) {
                $found = $candidate
                break
            }
        }
    }
    if ($null -eq $found) {
        $missing.Add($check.Name)
        Write-Host "  MISSING  $($check.Name) (looked for: $($check.Commands -join ', '))" -ForegroundColor Yellow
    } elseif (-not $Quiet) {
        Write-Host "  found    $($check.Name): $found"
    }
}

if ($missing.Count -gt 0) {
    Write-Host ""
    Write-Host "Missing tools: $($missing -join ', ')"
    Write-Host "Install them or add their directories to PATH, then run setup again."
    if ($MyInvocation.InvocationName -ne ".") {
        exit 1
    }
} else {
    if (-not $Quiet) {
        Write-Host ""
        Write-Host "Environment ready. CUKERNEL_ROOT=$KernelRoot"
    }
    if ($MyInvocation.InvocationName -ne ".") {
        exit 0
    }
}
