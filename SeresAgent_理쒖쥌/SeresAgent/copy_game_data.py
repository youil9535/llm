# ============================================================
# copy_game_data.py : 지금 PC의 게임 기록을 프로젝트 안 game_data 폴더로 복사
#   게임이 없는 컴퓨터(학교 노트북 등)에서도 실제 기록으로 시연하려고 쓴다.
#   실행: python copy_game_data.py   (또는 Copy-GameData.cmd 더블클릭)
# ============================================================
import os
import glob
import shutil

import rag_tools

source = rag_tools.find_game_folder()
if source is None or source == "game_data":
    print("이 PC에서 게임 기록 폴더(seresagent)를 찾지 못했습니다. 게임이 깔린 PC에서 실행하세요.")
else:
    target = os.path.join("game_data", "events")
    os.makedirs(target, exist_ok=True)
    count = 0
    for file_path in glob.glob(os.path.join(glob.escape(source), "events", "*.jsonl")):
        shutil.copy2(file_path, target)
        count += 1
    print(f"복사 완료: {source}")
    print(f"        → game_data\\events 에 기록 파일 {count}개")
    print("이제 SeresAgent 폴더를 통째로 USB 등에 담아 가면 됩니다.")
