@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1
if exist "runtime\python.exe" (
  "runtime\python.exe" -I -B -X utf8 pdf_tools_setup.py
  goto done
)
py -3 -I -B -c "import sys;sys.exit(sys.version_info < (3,11))" >nul 2>&1
if not errorlevel 1 (
  py -3 -I -B -X utf8 pdf_tools_setup.py
  goto done
)
python -I -B -c "import sys;sys.exit(sys.version_info < (3,11))" >nul 2>&1
if not errorlevel 1 (
  python -I -B -X utf8 pdf_tools_setup.py
  goto done
)
echo Use the Windows portable release or install Python 3.11 or later.
pause
exit /b 1
:done
set "result=%errorlevel%"
pause
exit /b %result%
