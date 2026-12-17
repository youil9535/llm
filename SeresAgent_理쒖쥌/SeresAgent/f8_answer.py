# ============================================================
# f8_answer.py : F8 질문 응답기
#   실행: python f8_answer.py   (또는 Run-F8-Answer.cmd 더블클릭)
#
#   1. 게임에서 F8 → 입력창에 질문 → [분석 요청]을 누르면
#      모드가 게임 기록 파일(events/*.jsonl)에 "analysis_request" 한 줄을 저장합니다.
#   2. 이 프로그램은 2초마다 그 파일을 확인해서 새 질문이 있으면
#      RAG(검색 + qwen3:8b)로 답을 만들어 Analysis/latest.md에 저장합니다.
#   3. 게임 위 답변 창(overlay.py)이 latest.md를 읽어 게임 화면 위에 보여 줍니다.
# ============================================================
import os
import json
import time
from datetime import datetime

import config
import rag_tools


def find_f8_questions(folder):
    # 게임 기록에서 F8 질문(analysis_request)만 찾아 [(기록번호, 질문), ...] 로 돌려준다
    questions = []
    events_folder = os.path.join(folder, "events")
    if not os.path.isdir(events_folder):
        return questions
    for file_name in sorted(os.listdir(events_folder)):
        if not file_name.endswith(".jsonl"):
            continue
        f = open(os.path.join(events_folder, file_name), "r", encoding="utf-8", errors="replace")
        for line in f:
            if "analysis_request" not in line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue                     # 모드가 아직 쓰는 중인 줄일 수 있음
            if event.get("kind") == "analysis_request":
                text = rag_tools.get_text(event.get("payload", {}).get("text")).strip()
                if text:
                    questions.append((event.get("id"), text))
        f.close()
    return questions


def save_history(question, answer, evidence):
    # 사이트에서도 볼 수 있게 질문·답·근거를 한 줄씩 기록한다
    evidence_list = []
    for doc, score in evidence:
        evidence_list.append({"kind": doc.metadata.get("kind"), "id": doc.metadata.get("id"),
                              "distance": score, "text": doc.page_content})
    item = {"time": f"{datetime.now():%Y-%m-%d %H:%M:%S}", "question": question,
            "answer": answer, "evidence": evidence_list}
    os.makedirs(os.path.dirname(config.F8_HISTORY_FILE), exist_ok=True)
    f = open(config.F8_HISTORY_FILE, "a", encoding="utf-8")
    f.write(json.dumps(item, ensure_ascii=False) + "\n")
    f.close()


def answer_one(question, db):
    # 질문 하나에 답하고 파일로 저장한다
    print(f"[{datetime.now():%H:%M:%S}] F8 질문: {question}")
    rag_tools.save_answer(question, "답변을 만드는 중입니다...", [])   # 게임 위 창에 먼저 표시
    try:
        answer, evidence = rag_tools.answer_question(db, question)
    except Exception as error:
        answer, evidence = f"오류: {error}\nOllama가 켜져 있는지 확인하세요.", []
    rag_tools.save_answer(question, answer, evidence)
    save_history(question, answer, evidence)
    print("   → 답변 저장 완료:", answer[:60].replace("\n", " "), "...")


def main():
    print("SeresAgent F8 질문 응답기")

    # 1) 게임 기록 폴더 정하기
    #    config.py가 연습용(sample_data)이면 내 PC에서 실제 게임 폴더를 자동으로 찾아 본다
    folder = config.DATA_FOLDER
    if folder == "sample_data":
        found = rag_tools.find_game_folder()
        if found:
            folder = found
            print("실제 게임 기록 폴더를 찾았습니다.")
        else:
            print("[주의] 실제 게임 기록 폴더를 못 찾아서 연습용 sample_data를 봅니다.")
            print("       게임 F8 질문을 받으려면 config.py의 DATA_FOLDER를 내 seresagent 폴더로 바꾸세요.")
    print("게임 기록 폴더:", os.path.abspath(folder))
    if not os.path.isdir(os.path.join(folder, "events")):
        print("[주의] 이 폴더에 events 폴더가 없습니다. 경로를 확인하세요.")

    # 2) 켜자마자 미리 학습해 둔다 (첫 질문이 빨리 나오게)
    print("자료 학습 중... (처음 한 번은 오래 걸릴 수 있음)")
    game_docs, skipped = rag_tools.load_game_documents(folder)
    db = None
    learned_ids = set()                  # 이미 벡터 DB에 넣은 기록 번호
    try:
        db = rag_tools.create_vector_db(game_docs + rag_tools.load_knowledge_documents())
        for doc in game_docs:
            learned_ids.add(doc.metadata["id"])
        print(f"학습 완료: 게임 기록 {len(game_docs)}개")
    except Exception as error:
        print(f"[오류] 학습 실패: {error}")
        print(f"       Ollama가 켜져 있는지, ollama pull {config.EMBED_MODEL} 을 했는지 확인하세요.")

    # 3) 켜기 전에 있던 질문은 이미 처리한 것으로 보고 건너뛴다 (옛날 질문에 한꺼번에 답하지 않게)
    done_ids = set()
    for question_id, question in find_f8_questions(folder):
        done_ids.add(question_id)
    print(f"이전 질문 {len(done_ids)}개는 건너뜁니다.")
    print("\n이제 게임에서 F8 → 질문 입력 → [분석 요청]을 누르세요. 끄려면 창을 닫으세요.\n")

    # 4) 2초마다 새 질문 확인
    wait_count = 0
    while True:
        for question_id, question in find_f8_questions(folder):
            if question_id in done_ids:
                continue
            done_ids.add(question_id)

            # 새로 생긴 게임 기록만 벡터 DB에 추가한다 (전부 다시 만들면 느려서)
            game_docs, skipped = rag_tools.load_game_documents(folder)
            new_docs = []
            for doc in game_docs:
                if doc.metadata["id"] not in learned_ids:
                    new_docs.append(doc)
            try:
                if db is None:
                    db = rag_tools.create_vector_db(game_docs + rag_tools.load_knowledge_documents())
                elif len(new_docs) > 0:
                    print(f"   새 기록 {len(new_docs)}개 추가 학습")
                    rag_tools.add_to_vector_db(db, new_docs)
                for doc in new_docs:
                    learned_ids.add(doc.metadata["id"])
            except Exception as error:
                message = f"학습 오류: {error}\nOllama가 켜져 있는지 확인하세요."
                print("  ", message)
                rag_tools.save_answer(question, message, [])
                continue

            answer_one(question, db)

        # 30초마다 살아 있다고 알려 준다
        wait_count += 1
        if wait_count % 15 == 0:
            print(f"[{datetime.now():%H:%M:%S}] 질문 기다리는 중... (F8 질문 지금까지 {len(done_ids)}개)")
        time.sleep(2)            # 2초 쉬고 다시 확인


if __name__ == "__main__":
    main()
