# ============================================================
# SeresAgent 설정 파일
# 내 컴퓨터에 맞게 바꿔야 하는 값은 모두 여기에 모아 두었습니다.
# ============================================================

# 1. Ollama 모델 이름 (ollama pull 로 받은 이름과 같아야 함)
LLM_MODEL = "qwen3:8b"      # 답변을 만드는 모델
EMBED_MODEL = "bge-m3"      # 문장을 벡터(숫자)로 바꾸는 임베딩 모델

# 2. 게임 모드가 기록을 저장하는 폴더
#    - 처음에는 연습용 모의 데이터(sample_data)를 사용합니다.
#    - 실제 게임 기록을 쓰려면 아래 경로를 내 seresagent 폴더로 바꾸세요.
#      공식 런처 예:  r"C:\Users\내이름\AppData\Roaming\.minecraft\seresagent"
#      Prism 런처 예: r"C:\Users\내이름\AppData\Roaming\PrismLauncher\instances\인스턴스이름\minecraft\seresagent"
DATA_FOLDER = "sample_data"

# 3. 검색 설정 (수업 예제와 같은 값)
CHUNK_SIZE = 500        # 문서를 자르는 크기(글자 수)
CHUNK_OVERLAP = 50      # 앞 조각과 겹치게 할 글자 수
SEARCH_K = 2            # 질문과 가까운 문서를 몇 개 찾을지

# 4. 근거 거리 상한
#    FAISS 검색 점수는 '거리'라서 작을수록 질문과 비슷합니다.
#    이 값보다 먼 문서는 근거로 쓰지 않고 "근거 부족"이라고 답합니다. (지어낸 답 방지)
MAX_DISTANCE = 1.2

# 5. 최신 답변을 저장할 파일 (게임 위 답변 창이 이 파일을 읽습니다)
ANSWER_FILE = "Analysis/latest.md"
F8_HISTORY_FILE = "Analysis/f8_history.jsonl"
