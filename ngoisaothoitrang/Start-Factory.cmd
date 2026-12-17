@echo off
cd /d "%~dp0"
python -c "import PIL,numpy" 2>nul
if errorlevel 1 python -m pip install -r production/requirements.txt
if errorlevel 1 goto failed
python tools/factory.py --open
:failed
pause
