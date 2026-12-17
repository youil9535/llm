@echo off
chcp 65001 >nul
cd /d "%~dp0"
title SeresAgent F8 질문 응답기
set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY python -c "import sys" >nul 2>&1 && set "PY=python"
if not defined PY (echo Python이 없습니다. 먼저 Install.cmd 안내대로 Python을 설치하세요. & pause & exit /b 1)
%PY% -X utf8 f8_answer.py
pause
