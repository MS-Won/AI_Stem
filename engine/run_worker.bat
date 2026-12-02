@echo off
REM MS Audio 워커: 업로드된 곡을 이 PC에서 MR로 만든다. 창을 닫으면 멈춘다.
cd /d "%~dp0"
chcp 65001 >nul
.venv\Scripts\python -m mrengine.worker.main
pause
