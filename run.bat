@echo off
python -V >nul 2>nul && (python "%~dp0run.py" %* & exit /b)
py -3 -V >nul 2>nul && (py -3 "%~dp0run.py" %* & exit /b)
echo Python 3 is required. Download it from https://www.python.org/downloads/
if "%~1"=="" pause
exit /b 1
