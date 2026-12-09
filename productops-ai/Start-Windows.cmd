@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  py -3.12 -m venv .venv
  if errorlevel 1 goto fail
)
if not exist .venv\installed.flag (
  .venv\Scripts\python.exe -m pip install -r requirements.lock
  if errorlevel 1 goto fail
  .venv\Scripts\python.exe -m pip check
  if errorlevel 1 goto fail
  echo installed>.venv\installed.flag
)
echo Go to http://127.0.0.1:8501 in your browser. Press Ctrl+C to stop.
.venv\Scripts\python.exe -m streamlit run app.py --server.headless false
if errorlevel 1 goto fail
exit /b 0
:fail
echo Check that Python 3.12 and the Python launcher are installed. See README.md for manual setup.
pause
exit /b 1
