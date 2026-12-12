@echo off
setlocal EnableExtensions

for %%I in ("%~dp0..") do set "KIT_ROOT=%%~fI"
if not defined CUKERNEL_ROOT (
    for %%I in ("%KIT_ROOT%\..\CuKernel") do set "CUKERNEL_ROOT=%%~fI"
)

if not exist "%CUKERNEL_ROOT%\tools\linker\culinker.py" (
    echo CuCo cu-link: culinker.py was not found under "%CUKERNEL_ROOT%". 1>&2
    echo Set CUKERNEL_ROOT to the CuKernel checkout and try again. 1>&2
    exit /b 2
)

set "PYTHONPATH=%CUKERNEL_ROOT%\tools;%PYTHONPATH%"

where python >nul 2>nul
if errorlevel 1 goto :try_py
python "%CUKERNEL_ROOT%\tools\linker\culinker.py" %*
exit /b %errorlevel%

:try_py
where py >nul 2>nul
if errorlevel 1 (
    echo CuCo cu-link: Python 3 was not found on PATH. 1>&2
    exit /b 9009
)
py -3 "%CUKERNEL_ROOT%\tools\linker\culinker.py" %*
exit /b %errorlevel%
