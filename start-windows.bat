@echo off
rem Laravel Dev for Windows: installs its Python packages once, then opens the app.
rem Needs Python 3.10+ from python.org (tick "Add python.exe to PATH").
setlocal
cd /d "%~dp0"
where py >nul 2>nul && (set "PY=py -3") || (set "PY=python")
where pyw >nul 2>nul && (set "PYW=pyw -3") || (set "PYW=pythonw")
%PY% -c "import webview, pymysql" >nul 2>nul || (
  echo Installing Laravel Dev's Python packages...
  %PY% -m pip install --user -r requirements.txt || (echo. & echo Could not install the packages. Is Python installed? & pause & exit /b 1)
)
start "" %PYW% ui\app.py
