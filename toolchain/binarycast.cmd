@echo off
setlocal EnableExtensions

for %%I in ("%~dp0..") do set "KIT_ROOT=%%~fI"
if not defined CUKERNEL_ROOT (
    for %%I in ("%KIT_ROOT%\..\CuKernel") do set "CUKERNEL_ROOT=%%~fI"
)

if defined BINARYCAST (
    set "BINARYCAST_SCRIPT=%BINARYCAST%"
    goto :run_script
)

if exist "%CUKERNEL_ROOT%\tools\binarycast\__init__.py" (
    set "PYTHONPATH=%CUKERNEL_ROOT%\tools;%PYTHONPATH%"
    goto :run_module
)

if exist "%CUKERNEL_ROOT%\tools\binarycast\binarycast.py" (
    set "BINARYCAST_SCRIPT=%CUKERNEL_ROOT%\tools\binarycast\binarycast.py"
    goto :run_script
)
if exist "%CUKERNEL_ROOT%\tools\binarycast\main.py" (
    set "BINARYCAST_SCRIPT=%CUKERNEL_ROOT%\tools\binarycast\main.py"
    goto :run_script
)

echo CuCo binarycast: the converter was not found under "%CUKERNEL_ROOT%\tools\binarycast". 1>&2
echo Set CUKERNEL_ROOT or set BINARYCAST to the binarycast Python entry point. 1>&2
exit /b 2

:run_module
where python >nul 2>nul
if errorlevel 1 goto :module_try_py
python -m binarycast %*
exit /b %errorlevel%
:module_try_py
where py >nul 2>nul
if errorlevel 1 (
    echo CuCo binarycast: Python 3 was not found on PATH. 1>&2
    exit /b 9009
)
py -3 -m binarycast %*
exit /b %errorlevel%

:run_script
if not exist "%BINARYCAST_SCRIPT%" (
    echo CuCo binarycast: the entry point "%BINARYCAST_SCRIPT%" was not found. 1>&2
    exit /b 2
)
where python >nul 2>nul
if errorlevel 1 goto :script_try_py
python "%BINARYCAST_SCRIPT%" %*
exit /b %errorlevel%
:script_try_py
where py >nul 2>nul
if errorlevel 1 (
    echo CuCo binarycast: Python 3 was not found on PATH. 1>&2
    exit /b 9009
)
py -3 "%BINARYCAST_SCRIPT%" %*
exit /b %errorlevel%
