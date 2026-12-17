# ============================================================
# overlay.py : 게임 위에 떠 있는 '최신 답변' 창
#   실행: python overlay.py   (또는 Run-Overlay.cmd 더블클릭)
#
#   Analysis/latest.md 파일을 1초마다 읽어서 창에 보여 줍니다.
#   tkinter는 파이썬에 기본으로 들어 있어서 따로 설치할 필요가 없습니다.
#   마인크래프트는 '창 모드' 또는 '테두리 없는 창 모드'로 실행해야 위에 보입니다.
# ============================================================
import os
import re
import tkinter as tk

import config

EMPTY_TEXT = "아직 답변이 없습니다.\n게임에서 F8로 질문하거나, 사이트에서 질문하면 여기에 표시됩니다."

# 창 만들기
window = tk.Tk()
window.title("SeresAgent 최신 답변")
window.geometry("520x440+20+80")         # 가로x세로+왼쪽위치+위쪽위치
window.attributes("-topmost", True)      # 항상 다른 창(게임) 위에 표시
window.attributes("-alpha", 0.88)        # 약간 투명하게
window.configure(bg="#1e2430")

label = tk.Label(window, text=EMPTY_TEXT, justify="left", anchor="nw", wraplength=490,
                 font=("맑은 고딕", 12), fg="#f0f0f0", bg="#1e2430", padx=12, pady=10)
label.pack(fill="both", expand=True)


def refresh():
    # 답변 파일을 읽어서 글자를 바꾸고, 1초(1000ms) 뒤에 다시 실행한다
    if os.path.exists(config.ANSWER_FILE):
        f = open(config.ANSWER_FILE, "r", encoding="utf-8", errors="replace")
        text = f.read(20000)                 # 너무 긴 파일은 앞부분만
        f.close()
        text = re.sub(r"§.", "", text)       # 마인크래프트 색깔 코드(§a 등) 제거
        if text.strip():
            label.config(text=text)
    else:
        label.config(text=EMPTY_TEXT)
    window.after(1000, refresh)


refresh()
window.mainloop()
