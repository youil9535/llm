@echo off
cd /d "%~dp0"
title SeresAgent Overlay
set "PYW="
pyw -3 -c "import sys" >nul 2>&1 && set "PYW=pyw -3"
if not defined PYW pythonw -c "import sys" >nul 2>&1 && set "PYW=pythonw"
if not defined PYW (echo Python이 없습니다. 먼저 Install.cmd 안내대로 Python을 설치하세요. & pause & exit /b 1)
start "" %PYW% -X utf8 overlay.py
