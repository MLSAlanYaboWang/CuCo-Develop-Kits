@echo off
setlocal EnableExtensions

set "HERE=%~dp0"
for %%I in ("%HERE%..\..") do set "KIT_ROOT=%%~fI"
if not defined CUKERNEL_ROOT (
    for %%I in ("%KIT_ROOT%\..\CuKernel") do set "CUKERNEL_ROOT=%%~fI"
)
if not exist "%HERE%build" mkdir "%HERE%build"

echo [cuex-app] compiling main.cpp
call "%KIT_ROOT%\toolchain\cc.cmd" "%HERE%main.cpp" -c -o "%HERE%build\main.o"
if errorlevel 1 exit /b 1

echo [cuex-app] linking main.cuex
call "%KIT_ROOT%\toolchain\cu-link.cmd" "%HERE%build\main.o" ^
    -o "%HERE%build\main.cuex" --entry _start --image-base 0x10000000000
if errorlevel 1 exit /b 1

echo [cuex-app] wrote "%HERE%build\main.cuex"
exit /b 0
