@echo off
setlocal
chcp 65001 >nul
title MIORA Dorm - Naiwa
if exist "%~dp0..\..\Dorm-v2\MIORA\MIORA.exe" (
  cd /d "%~dp0..\..\Dorm-v2\MIORA" || goto missing
) else (
  cd /d "%~dp0课程文件\元宇宙\Dorm-v2\MIORA" || goto missing
)
if not exist "web\assets\dorm3d\Naiwa-V3.vrm" goto missing
if not exist "MIORA.exe" goto missing
set "MIORA_DATA_DIR=%CD%\data"
set "DORM_EXE=%CD%\MIORA.exe"
powershell.exe -NoProfile -Command "$p=Get-NetTCPConnection -LocalPort 4174 -State Listen -ErrorAction SilentlyContinue; if(!$p){exit 0}; if(($p|ForEach-Object {(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).Path}) -contains $env:DORM_EXE){exit 10}; exit 11"
if errorlevel 11 goto occupied
if errorlevel 10 (
  if /i not "%~1"=="--no-open" start "" "http://127.0.0.1:4174/"
  exit /b 0
)
echo MIORA 宿舍 · 奶娃   http://127.0.0.1:4174/
echo 保留此窗口，按 Ctrl+C 退出。摄像头请在「视觉互动」内手动开启。
if /i "%~1"=="--no-open" (
  "%DORM_EXE%" --port 4174 --no-open
) else (
  "%DORM_EXE%" --port 4174
)
if not errorlevel 1 exit /b 0
echo 启动失败，请检查上方信息。
goto failed
:occupied
echo 端口 4174 已被其他程序占用。请先关闭占用该端口的程序。
goto failed
:missing
echo 未找到宿舍程序或奶娃模型，请确认文件夹路径。
:failed
pause
exit /b 1
