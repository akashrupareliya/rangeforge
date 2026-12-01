@echo off
setlocal
cd /d "%~dp0"
if defined RANGEFORGE_PYTHON (
  "%RANGEFORGE_PYTHON%" scripts\bootstrap.py
  goto result
)
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" scripts\bootstrap.py
  goto result
)
for %%V in (3.13 3.12 3.11) do (
  py -%%V -c "import struct; assert struct.calcsize('P') == 8" >nul 2>&1
  if not errorlevel 1 (
    py -%%V scripts\bootstrap.py
    goto result
  )
)
python -c "import sys,struct; assert (3,11)<=sys.version_info[:2]<=(3,13) and struct.calcsize('P')==8" >nul 2>&1
if not errorlevel 1 (
  python scripts\bootstrap.py
  goto result
)
echo Supported Python was not found.
echo Install Python 3.12 or 3.13 64-bit from https://www.python.org/downloads/windows/
echo Enable the Python launcher or Add Python to PATH, then double-click this file again.
if not defined RANGEFORGE_NO_PAUSE pause
exit /b 1
:result
set "RESULT=%errorlevel%"
if not "%RESULT%"=="0" echo Installation failed. Review the error above. Your data is preserved.
if not defined RANGEFORGE_NO_PAUSE pause
exit /b %RESULT%
