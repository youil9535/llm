# ============================================================
# test_check.py : 기능 검증 테스트
#   python test_check.py           → Ollama 없이 되는 테스트 4개
#   python test_check.py --ollama  → 실제 bge-m3·qwen3:8b로 RAG 테스트 2개 추가
# ============================================================
import os
import sys
import json
import shutil
import tempfile

import rag_tools
import f8_answer
from damage import calculate_damage, EXAMPLE_ME, EXAMPLE_MOB

results = []     # (테스트 이름, 통과 여부, 설명)


def check(name, passed, detail):
    results.append((name, passed, detail))


# 정상 1 : 모의 게임 기록 읽기 - 채팅·깨진 줄·미완성 대사는 빠져야 함
docs, skipped = rag_tools.load_game_documents("sample_data")
ids = [doc.metadata["id"] for doc in docs]
kinds = [doc.metadata["kind"] for doc in docs]
check("정상 1: 게임 기록 읽기",
      len(docs) == 12 and "chat" not in kinds and "mock-012" not in ids,
      f"문서 {len(docs)}개, 건너뛴 줄 {skipped}개 (채팅·깨진 JSON·미완성 대사 제외)")

# 정상 2 : 데미지 계산 - 손으로 계산한 값 462.84와 같아야 함
result = calculate_damage(EXAMPLE_ME, EXAMPLE_MOB)
check("정상 2: 데미지 계산",
      abs(result["일반 평균"] - 462.84) < 0.01,
      f"일반 평균 {result['일반 평균']:.2f} (손계산 462.84), 기대 평균 {result['기대 평균']:.2f}")

# 예외 1 : 없는 폴더 → 문서 0개 (프로그램이 멈추지 않아야 함)
docs, skipped = rag_tools.load_game_documents("없는_폴더")
check("예외 1: 기록 폴더 없음", len(docs) == 0, "문서 0개 → 사이트는 '게임 기록이 없습니다' 경고")

# 예외 2 : F8 질문은 찾되, 근거 문서에는 넣지 않아야 함 (질문이 자기 자신을 근거로 잡지 않게)
temp = tempfile.mkdtemp()
shutil.copytree("sample_data", os.path.join(temp, "data"))
f = open(os.path.join(temp, "data", "events", "mock_events.jsonl"), "a", encoding="utf-8")
f.write(json.dumps({"schema_version": 1, "id": "f8-test", "kind": "analysis_request",
                    "payload": {"text": "연금술사 NPC 조건은?"}}, ensure_ascii=False) + "\n")
f.close()
found = f8_answer.find_f8_questions(os.path.join(temp, "data"))
docs, skipped = rag_tools.load_game_documents(os.path.join(temp, "data"))
check("예외 2: F8 질문 처리",
      found == [("f8-test", "연금술사 NPC 조건은?")] and "f8-test" not in [d.metadata["id"] for d in docs],
      "F8 질문 1개 찾음, 근거 문서에는 포함 안 됨")
shutil.rmtree(temp)

# 실제 Ollama 테스트 (선택)
if "--ollama" in sys.argv:
    game_docs, skipped = rag_tools.load_game_documents("sample_data")
    db = rag_tools.create_vector_db(game_docs + rag_tools.load_knowledge_documents())

    answer, evidence = rag_tools.answer_question(db, "연금술사 NPC는 어떤 조건에서 이야기가 달라지나?")
    found_ids = [doc.metadata["id"] for doc, score in evidence]
    check("정상 3: RAG 질문 → 근거 답변", len(evidence) > 0,
          f"근거 {found_ids} / 답변: {answer[:50]}...")

    answer, evidence = rag_tools.answer_question(db, "오늘 서울 날씨 알려줘")
    check("예외 3: 관련 없는 질문 → 판단 보류", len(evidence) == 0 and answer.startswith("근거 부족"),
          f"근거 {len(evidence)}개 → {answer[:30]}")

# 결과 출력
print()
print("SeresAgent 기능 검증 결과")
print("-" * 70)
passed_count = 0
for name, passed, detail in results:
    if passed:
        passed_count += 1
        print("PASS ", name, " | ", detail)
    else:
        print("FAIL ", name, " | ", detail)
print("-" * 70)
print(f"{passed_count}/{len(results)} 통과")
