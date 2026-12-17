# SeresAgent — Claude Code 인계 문서

JIS(지능정보시스템) 기말 프로젝트, B 트랙(웹사이트형 AI 서비스). 전문대 1학년 수준으로 **수업 코드 스타일**을 유지하는 것이 최우선이다.
마인크래프트 서버 SERES ONLINE 게임 기록(JSONL)을 로컬 RAG(Ollama bge-m3 + FAISS + qwen3:8b)로 검색해 근거와 함께 답하고, 가이드 공식으로 데미지를 계산한다.

## 코드 규칙 (꼭 지킬 것)
- 수업 11주차 `05_web_pdf_rag_gui.py` 스타일: 위에서 아래로 읽히는 코드, `st.session_state.db / messages`, `prompt | llm | StrOutputParser()`, for 반복문으로 context 누적.
- 클래스·데코레이터·제너레이터·복잡한 컴프리헨션 쓰지 않기. 함수는 짧게, 블록마다 한국어 주석.
- 설정값은 `config.py`에만. 새 라이브러리 추가하지 않기.
- 최적화보다 읽기 쉬움이 우선.

## 파일
```
SeresAgent/
├─ config.py       모델 이름, DATA_FOLDER(게임 기록 폴더), CHUNK 500/50, k=2, MAX_DISTANCE 1.2, 답변 파일 경로
├─ rag_tools.py    load_game_documents(JSONL→Document), load_knowledge_documents, create_vector_db,
│                  search(거리 상한), ask_llm(체인), answer_question, save_answer(Analysis/latest.md)
├─ app.py          Streamlit: 메뉴 '히든 추론 Q&A'(자료 학습 버튼 → 채팅, F8 기록 펼침) / '데미지 계산기'
├─ damage.py       calculate_damage(me, mob) - 가이드 2026.11.18 공식 + 올스탯 패치(올스탯%는 투자분만)
├─ f8_answer.py    while 루프 2초: events의 analysis_request(F8 질문) 감지 → 답변 → latest.md + Analysis/f8_history.jsonl
├─ overlay.py      tkinter 항상 위 창, latest.md 1초마다 표시
├─ test_check.py   오프라인 4개(정상2·예외2), --ollama 시 실제 모델 2개 추가
├─ knowledge/damage_formula.md, sample_data/events/mock_events.jsonl ([모의] 데이터, 예외 줄 포함)
└─ Install.cmd, Run-App.cmd, Run-F8-Answer.cmd, Run-Overlay.cmd (py 런처 → python 순으로 찾음)
../mod/seres-dialog-log-0.1.0.jar   직접 만든 대화창 기록 모드. DialogScreen(class_11473)의 Dialog 레코드를 리플렉션으로 훑어 Text만 모아 events/dialog-*.jsonl에 kind=dialog_text로 저장. 소스: ../mod/seres-dialog-log-source
../mod/seresagent-fabric-0.3.1+1.21.11.jar   수정 안 한 원본 모드 (소스 없음). F8 질문은 events에 analysis_request로 저장만 함.
```

## 상태
- 오프라인 테스트 4/4 통과. 실제 Ollama로는 아직 미실행 → `python test_check.py --ollama` 결과로 발표 9번 슬라이드 갱신 필요.
- 데미지 공식은 이전 버전과 3000개 무작위 입력에서 완전히 일치 확인. 손계산 462.84.
- 사용자 환경: Windows, Python 3.14, Prism Launcher(Fabric Loader 0.20.1, Fabric API 0.141.7). 실제 기록을 쓰려면 config.py의 DATA_FOLDER를 Prism 인스턴스의 `minecraft\seresagent`로.

## 남은 일
1. 실제 모델로 테스트 실행 후 결과를 PPT(202618004김유일_기말발표.pptx 9번)에 반영.
2. 관통 적용 순서는 추정값. 실측으로 확인.
3. 게임 F8 화면 안에 답 표시는 seresagent 소스가 없어 불가 → overlay 창으로 대신.
5. seres-dialog-log는 실제 게임에서 아직 미검증 (스텁 테스트만 통과). 실행 후 events/dialog-*.jsonl 생기는지 확인.
4. (선택) 수업 14~15주차처럼 Agent(Tool: 게임기록검색·데미지계산)로 확장 — 발표 11번 '향후 계획'.
