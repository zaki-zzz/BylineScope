@echo off
setlocal
cd /d "%~dp0"
py -3 -c "import sys;sys.exit(sys.version_info < (3,11))" >nul 2>&1
if not errorlevel 1 (
  py -3 -B -X utf8 serve.py
  goto done
)
python -c "import sys;sys.exit(sys.version_info < (3,11))" >nul 2>&1
if not errorlevel 1 (
  python -B -X utf8 serve.py
  goto done
)
echo Please install Python 3.11 or later from https://www.python.org/downloads/
echo For a preview without Python, open index.html in your browser.
pause
exit /b 1
:done
if errorlevel 1 pause
endlocal
