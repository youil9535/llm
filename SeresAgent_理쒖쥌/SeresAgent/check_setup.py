# ============================================================
# check_setup.py : 시연 전 점검 (다른 컴퓨터에서 처음 켤 때 실행)
#   실행: python check_setup.py   (또는 Check.cmd 더블클릭)
#   파이썬, 패키지, Ollama, 모델, 게임 기록 폴더를 차례로 확인한다.
# ============================================================
import os
import warnings
warnings.filterwarnings("ignore")   # 패키지 안내 경고는 숨긴다
import sys
import json
import urllib.request

import config

problems = 0


def ok(message):
    print("  [OK]  ", message)


def bad(message, fix):
    global problems
    problems += 1
    print("  [X]   ", message)
    print("         →", fix)


print("SeresAgent 시연 전 점검\n")

# 1. 파이썬 버전
print("1. 파이썬")
if sys.version_info >= (3, 10):
    ok(f"Python {sys.version.split()[0]}")
else:
    bad(f"Python {sys.version.split()[0]} (너무 낮음)", "Python 3.10 이상을 설치하세요.")

# 2. 패키지
print("2. 패키지")
for name in ["streamlit", "langchain_core", "langchain_community", "langchain_ollama", "langchain_text_splitters", "faiss"]:
    try:
        __import__(name)
        ok(name)
    except ImportError:
        bad(f"{name} 없음", "Install.cmd 를 실행하세요.")

# 3. Ollama 서버와 모델
print("3. Ollama")
try:
    answer = urllib.request.urlopen("http://localhost:11434/api/tags", timeout=5).read()
    models = []
    for model in json.loads(answer)["models"]:
        models.append(model["name"])
    ok("Ollama 실행 중")
    for need in [config.LLM_MODEL, config.EMBED_MODEL]:
        found = False
        for name in models:
            if name == need or name == need + ":latest":
                found = True
        if found:
            ok(f"모델 {need}")
        else:
            bad(f"모델 {need} 없음", f"명령 프롬프트에서 ollama pull {need}")
except Exception:
    bad("Ollama에 연결 안 됨", "Ollama를 설치하고 실행하세요 (작업표시줄에 라마 아이콘).")

# 4. 게임 기록 폴더
print("4. 게임 기록")
import rag_tools  # noqa: E402  (패키지 확인 뒤에 불러온다)

folder = config.DATA_FOLDER
if folder == "sample_data":
    found = rag_tools.find_game_folder()
    if found:
        folder = found
docs, skipped = rag_tools.load_game_documents(folder)
if folder == "sample_data":
    print("  [!]   실제 게임 기록이 없어서 연습용 sample_data 를 씁니다.")
    print("         → 실제 기록으로 시연하려면 집 PC에서 Copy-GameData.cmd 를 실행해 game_data 를 만들어 오세요.")
elif folder == "game_data":
    ok(f"복사해 온 게임 기록(game_data) 사용: 기록 {len(docs)}개")
else:
    ok(f"게임 기록 폴더: {folder} (기록 {len(docs)}개)")

print()
if problems == 0:
    print("모두 정상입니다. Run-App.cmd 로 시작하세요.")
else:
    print(f"문제 {problems}개. 위의 → 안내대로 고친 뒤 다시 실행하세요.")
