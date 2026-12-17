@echo off
rem =====================================================================
rem  build.bat - wrapper for build_exe.py (3ds Max Script Manager, §16)
rem
rem  ASCII only on purpose: a .bat with Cyrillic text turns into garbage in
rem  cmd.exe with the default code page. All Russian messages come from
rem  Python, which switches its own streams to UTF-8.
rem
rem  Usage (double click works too - the builder waits for Enter at the end):
rem    build.bat                    build both .exe into OUT\
rem    build.bat --dry-run          show the plan and commands only
rem    build.bat --only app         app only, without the launcher
rem    build.bat --only launcher    launcher only
rem    build.bat --clean-all        drop build\temp and build\spec first
rem
rem  Any argument is passed to build_exe.py as is.
rem =====================================================================
setlocal EnableExtensions
set "BUILD_SCRIPT=%~dp0build_exe.py"

if not exist "%BUILD_SCRIPT%" (
    echo [ERROR] build_exe.py not found next to this .bat:
    echo         "%BUILD_SCRIPT%"
    pause
    exit /b 1
)

rem Any Python 3.10+ is fine: the builder relaunches itself if the interpreter is
rem older, so the fallback below only matters on a machine without the py launcher.
set "PY_CMD="
py -3 -c "import sys" >nul 2>&1 && set "PY_CMD=py -3"
if not defined PY_CMD python -c "import sys" >nul 2>&1 && set "PY_CMD=python"

if not defined PY_CMD (
    echo [ERROR] Python not found. Install Python 3.10 or newer ^(with the py launcher^)
    echo         and run this file again.
    pause
    exit /b 1
)

%PY_CMD% "%BUILD_SCRIPT%" %*
set "CODE=%ERRORLEVEL%"
endlocal & exit /b %CODE%
