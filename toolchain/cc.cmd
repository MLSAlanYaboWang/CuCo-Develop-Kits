@echo off
setlocal EnableExtensions

for %%I in ("%~dp0..") do set "KIT_ROOT=%%~fI"
if not defined CUKERNEL_ROOT (
    for %%I in ("%KIT_ROOT%\..\CuKernel") do set "CUKERNEL_ROOT=%%~fI"
)

if not exist "%CUKERNEL_ROOT%\sdk\include\cu\syscall.h" (
    echo CuCo cc: CuKernel SDK headers were not found under "%CUKERNEL_ROOT%". 1>&2
    echo Set CUKERNEL_ROOT to the CuKernel checkout and try again. 1>&2
    exit /b 2
)

if defined CXX (
    set "CLANG=%CXX%"
) else (
    where clang++ >nul 2>nul
    if errorlevel 1 (
        echo CuCo cc: clang++ was not found on PATH. 1>&2
        echo Install LLVM or set CXX to clang++.exe. 1>&2
        exit /b 9009
    )
    set "CLANG=clang++"
)

"%CLANG%" --target=x86_64-unknown-none-elf -std=c++20 -O2 -ffreestanding -nostdinc++ -fno-exceptions -fno-rtti -fno-threadsafe-statics -fno-use-cxa-atexit -fno-stack-protector -fno-pic -fno-pie -fno-builtin -fno-asynchronous-unwind-tables -fno-unwind-tables -mcmodel=large -mgeneral-regs-only -mno-mmx -mno-sse -mno-sse2 -mno-avx -mno-avx2 -mno-80387 -Wall -Wextra -Wpedantic -D__CUEX__=1 "-I%CUKERNEL_ROOT%\sdk\include" %*
exit /b %errorlevel%
