@echo off
chcp 65001 >nul
cd /d "%~dp0"
title SeresAgent 설치
if not exist "requirements.txt" (
  echo requirements.txt 를 찾지 못했습니다. 압축 파일 안에서 바로 실행한 것 같습니다.
  echo 압축 파일을 우클릭 - 모두 압축 풀기 - 풀린 SeresAgent 폴더에서 Install.cmd 를 다시 실행하세요.
  pause & exit /b 1
)
echo [1/3] Python 확인
set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY python -c "import sys" >nul 2>&1 && set "PY=python"
if not defined PY (
  echo Python이 설치되어 있지 않습니다.
  echo  1. https://www.python.org/downloads/ 에서 Python 3.12를 받아 설치하세요.
  echo  2. 설치 첫 화면 아래 "Add python.exe to PATH"를 꼭 체크하세요.
  echo  3. 설치가 끝나면 이 창을 닫고 Install.cmd 를 다시 실행하세요.
  echo  참고: 마이크로소프트 스토어 창이 열리면 닫으세요. 스토어 바로가기는 진짜 Python이 아닙니다.
  pause & exit /b 1
)
%PY% --version
echo [2/3] 파이썬 패키지 설치 (Streamlit, LangChain, FAISS)
%PY% -m pip install --upgrade pip
%PY% -m pip install -r requirements.txt || (echo 패키지 설치 실패. 위의 빨간 ERROR 줄을 확인하세요. & pause & exit /b 1)
echo [3/3] Ollama 모델 내려받기 (약 6GB)
ollama --version || (echo Ollama가 없습니다. https://ollama.com/download 에서 설치 후 다시 실행하세요. & pause & exit /b 1)
ollama pull qwen3:8b
ollama pull bge-m3
echo.
echo 설치 완료. 이제 Run-App.cmd 를 실행하세요.
pause
