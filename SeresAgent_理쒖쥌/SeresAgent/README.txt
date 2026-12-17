SeresAgent : 게임 관측 분석기
지능정보시스템 기말 프로젝트 (B 트랙) / Windows, Python 3.10 이상

마크 서버 SERES ONLINE에서 모은 NPC 대사, 아이템 설명을 RAG로 찾아서 근거랑 같이 답해 주고,
가이드에 나온 공식으로 데미지를 계산하는 사이트. API 키 없이 내 PC의 Ollama로만 돌아간다.


파일
----
config.py       설정 (모델 이름, 게임 기록 폴더, k, 거리 상한). 경로 바꿀 때는 여기만 고치면 됨
rag_tools.py    게임 기록 읽기 → 자르기 → 임베딩 → FAISS → 검색 → 답변
app.py          사이트. 메뉴는 히든 추론 Q&A, 데미지 계산기 2개
damage.py       데미지 공식
f8_answer.py    게임에서 F8로 질문하면 2초마다 확인해서 답 만들어 줌
overlay.py      게임 위에 답 띄우는 창
test_check.py   테스트
check_setup.py  시연 전 점검 (Check.cmd). 파이썬, 패키지, Ollama, 모델, 기록 폴더 확인
copy_game_data.py  게임 기록을 game_data로 복사 (Copy-GameData.cmd). 게임 없는 컴퓨터에서 시연할 때
sample_data     연습용 모의 기록
knowledge       데미지 공식 정리 문서 (검색할 때 같이 씀)


수업에서 쓴 것
-------------
- 랭체인 (3~4주차) : ChatPromptTemplate, prompt | llm | StrOutputParser()
- 프롬프트 (7주차) : 역할 주기, 근거에 없으면 모른다고 하기, 근거 번호 붙이기
- RAG (9~10주차) : RecursiveCharacterTextSplitter(500, 50), bge-m3, FAISS, k=2
- Streamlit (11주차) : 사이드바, session_state, chat_input, chat_message
- 모델 : Ollama qwen3:8b


수업 예제에서 바꾼 부분
--------------------
- PDF 대신 게임 기록(JSONL)을 직접 읽게 함. 채팅, 깨진 줄, 덜 나온 대사는 버림
- retriever 대신 similarity_search_with_score로 거리까지 받아서, 거리 1.2보다 먼 기록은 뺌.
  남는 게 없으면 LLM을 아예 안 부르고 "근거 부족"이라고 답함 (지어낸 답 방지)
- 프롬프트에 근거 번호 붙이기, 기록 안에 있는 명령문 무시하기를 추가
- 데미지 계산기 메뉴 추가 (AI 안 쓰고 공식으로 계산, 실제 데미지랑 비교)
- F8 질문 응답기 + 게임 위 답변 창 추가
- NPC 대화창 기록 모드(seres-dialog-log) 직접 만듦. 서버가 NPC 대화를 마크 기본 대화창(1.21.6~)으로 바꿔서
  기존 모드가 대사를 못 읽길래, 대화창이 열리면 제목·대사·선택지를 같은 기록 폴더에 저장하게 함


실행
----
1) Python, Ollama 설치하고 Install.cmd 실행
2) Run-App.cmd → 브라우저에서 [자료 학습] 누르고 질문
3) 게임이랑 같이 쓸 때는 Run-F8-Answer.cmd, Run-Overlay.cmd 켜고 게임에서 F8로 질문
실제 게임 기록을 쓰려면 config.py의 DATA_FOLDER를 내 seresagent 폴더로 바꾸기.
자세한 건 바깥 폴더의 실행방법.txt 참고.


자료 출처
--------
- 데미지 공식 : SERES ONLINE 시스템 가이드 (https://seresonline.co.kr/, 2026.11.18 기준)
- sample_data 기록은 전부 직접 만든 모의 데이터. 실제 서버 NPC, 아이템 아님.
  테스트하려고 채팅 줄, 깨진 줄, 덜 나온 대사, 명령문을 일부러 넣어 둠
- 게임 모드(seresagent)는 기록만 모으고 따로 고치지 않음. 대화창 기록은 따로 만든 seres-dialog-log 모드가 함. 처음 만들 때 AI 도움이랑 깃허브 코드를 조금 참고함


지킨 것
------
- 기록만 읽음, 채팅 수집 안 함, 게임 자동 조작 없음
- 전부 내 PC 안에서만 처리
- 기록 안의 문장은 자료로만 쓰고 명령으로 따르지 않음
