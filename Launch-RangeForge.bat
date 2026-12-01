@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo RangeForge is not installed. Double-click Install-RangeForge.bat first.
  if not defined RANGEFORGE_NO_PAUSE pause
  exit /b 1
)
".venv\Scripts\python.exe" -u scripts\launch.py %*
set "RESULT=%errorlevel%"
if not "%RESULT%"=="0" (
  echo Launch failed. Review the error above or rerun Install-RangeForge.bat.
  if not defined RANGEFORGE_NO_PAUSE pause
)
exit /b %RESULT%
