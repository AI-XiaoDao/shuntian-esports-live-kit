@echo off
chcp 65001 >nul
cd /d "%~dp0"
if exist "%~dp0顺天电竞一键配置.exe" (
  "%~dp0顺天电竞一键配置.exe" %*
) else (
  where python >nul 2>nul
  if errorlevel 1 (
    echo 未找到 "顺天电竞一键配置.exe" 或 Python，无法生成配置包。
    pause
    exit /b 1
  )
  python "%~dp0generator.py" --open %*
  pause
)
