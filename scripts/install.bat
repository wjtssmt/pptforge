@echo off
rem 将 pptforge 安装为 WorkBuddy 用户级技能（Windows cmd，建议以管理员身份运行）。
setlocal EnableExtensions
set "REPO_ROOT=%~dp0.."
for %%I in ("%REPO_ROOT%") do set "REPO_ROOT=%%~fI"
set "SKILL_DIR=%USERPROFILE%\.workbuddy\skills"
if not exist "%SKILL_DIR%" mkdir "%SKILL_DIR%"
set "LINK=%SKILL_DIR%\pptforge"
if exist "%LINK%" (
  echo 技能目录已存在：%LINK%
) else (
  mklink /J "%LINK%" "%REPO_ROOT%" >nul 2>&1
  if errorlevel 1 (
    echo 创建目录联接失败；请以管理员身份运行，或手动复制仓库到 %LINK%
  ) else (
    echo 已注册技能：%LINK% -^> %REPO_ROOT%
  )
)
if not exist "%REPO_ROOT%\.venv\Scripts\python.exe" (
  python -m venv "%REPO_ROOT%\.venv"
)
"%REPO_ROOT%\.venv\Scripts\python.exe" -m pip install -e "%REPO_ROOT%"
echo 安装完成。重启 WorkBuddy 会话后即可在对话中触发。
endlocal
