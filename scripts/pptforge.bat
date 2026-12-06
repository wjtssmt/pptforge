@echo off
rem pptforge 统一入口（Windows cmd）：自动定位仓库根目录，支持从任意工作目录调用。
setlocal EnableExtensions
set "SCRIPT_DIR=%~dp0"
for %%I in ("%SCRIPT_DIR%..") do set "REPO_ROOT=%%~fI"
set "PY=%REPO_ROOT%\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
set "PYTHONPATH=%REPO_ROOT%;%PYTHONPATH%"
"%PY%" -m pptforge %*
endlocal
