# ============================================================
# app.py : SeresAgent 사이트 (Streamlit)
#   실행: streamlit run app.py   (또는 Run-App.cmd 더블클릭)
#
#   메뉴 1. 히든 추론 Q&A : 게임 기록을 RAG로 검색해서 근거와 함께 답변
#   메뉴 2. 데미지 계산기 : 가이드 공식으로 데미지 계산 (계산은 코드가, AI는 사용 안 함)
#
#   구조는 수업 11주차 '웹·PDF RAG 챗봇'과 같습니다.
#   ① 세션 상태 준비 → ② 사이드바 → ③ 자료 학습 → ④ 대화 기록 출력 → ⑤ 질문·답변
# ============================================================
import os
import json
import streamlit as st

import config
import rag_tools
from damage import calculate_damage, WEAPONS, EXAMPLE_ME, EXAMPLE_MOB

st.set_page_config(page_title="SeresAgent", page_icon="🎮", layout="wide")


# ------------------------------------------------------------
# ① 세션 상태 초기화 (처음 한 번만)
#    db       : FAISS 벡터 DB
#    messages : 대화 기록 리스트
#    folder   : 지금 학습한 자료 폴더
# ------------------------------------------------------------
if "db" not in st.session_state:
    st.session_state.db = None
if "messages" not in st.session_state:
    st.session_state.messages = []
if "folder" not in st.session_state:
    st.session_state.folder = None


# ------------------------------------------------------------
# ② 사이드바 : 메뉴 선택
# ------------------------------------------------------------
st.sidebar.title("🎮 SeresAgent")
menu = st.sidebar.radio("메뉴", ["히든 추론 Q&A", "데미지 계산기"])


# ============================================================
# 메뉴 1. 히든 추론 Q&A
# ============================================================
if menu == "히든 추론 Q&A":
    st.title("🔎 히든 추론 Q&A")
    st.caption("게임에서 모은 NPC 대사·아이템 설명을 검색해서, 근거 번호와 함께 답합니다.")

    # 사이드바 : 자료 폴더 입력과 학습 버튼
    st.sidebar.subheader("📂 자료 설정")
    # config.py가 연습용이면 실제 게임 기록 폴더를 자동으로 찾아서 기본값으로 쓴다 (F8 응답기와 같은 방식)
    default_folder = config.DATA_FOLDER
    if default_folder == "sample_data" and rag_tools.find_game_folder():
        default_folder = rag_tools.find_game_folder()
    folder = st.sidebar.text_input("게임 기록 폴더 (연습용은 sample_data)", default_folder)
    if folder.strip() == "sample_data":
        st.sidebar.info("지금은 연습용 모의 데이터예요.")

    # 폴더가 바뀌면 기존 DB와 대화 기록을 지운다 (다른 자료의 답이 섞이지 않게)
    if st.session_state.folder != folder:
        st.session_state.db = None
        st.session_state.messages = []
        st.session_state.folder = folder

    # ③ 자료 학습 버튼 : 문서 로딩 → 분할 → 임베딩 → FAISS
    if st.sidebar.button("자료 학습"):
        game_docs, skipped = rag_tools.load_game_documents(folder)
        if len(game_docs) == 0:
            st.sidebar.warning("게임 기록이 없습니다. 폴더 안에 events 폴더와 .jsonl 파일이 있는지 확인하세요.")
        else:
            docs = game_docs + rag_tools.load_knowledge_documents()
            try:
                with st.spinner("자료를 학습하는 중입니다... (bge-m3 임베딩)"):
                    st.session_state.db = rag_tools.create_vector_db(docs)
                st.session_state.messages = []
                st.sidebar.success(f"학습 완료! 게임 기록 {len(game_docs)}개 (건너뛴 줄 {skipped}개)")
            except Exception as error:
                st.sidebar.error(f"학습 실패: {error}\nOllama가 켜져 있는지, ollama pull {config.EMBED_MODEL} 을 했는지 확인하세요.")

    if st.sidebar.button("대화 기록 삭제"):
        st.session_state.messages = []

    if st.session_state.db is None:
        st.info("👈 왼쪽에서 [자료 학습]을 먼저 눌러 주세요.")

    # 게임 F8에서 받은 질문 기록 (f8_answer.py가 저장한 파일)
    # Streamlit은 버튼을 눌러야 화면이 바뀌어서, 이 부분만 3초마다 저절로 다시 그리게 한다 (st.fragment)
    @st.fragment(run_every=3)
    def show_f8_history():
        if not os.path.exists(config.F8_HISTORY_FILE):
            st.caption("🎮 게임에서 F8로 질문하면 여기에 자동으로 나타납니다. (F8 응답기를 켜 두세요)")
            return
        f = open(config.F8_HISTORY_FILE, "r", encoding="utf-8")
        f8_list = []
        for line in f:
            if line.strip():
                f8_list.append(json.loads(line))
        f.close()
        if len(f8_list) == 0:
            return

        # 가장 최근 F8 질문은 펼쳐서 보여 준다
        latest = f8_list[-1]
        st.subheader("🎮 게임(F8)에서 받은 최근 질문")
        st.markdown(f"**Q. {latest['question']}**  ({latest['time']})")
        st.write(latest["answer"])
        for number, ev in enumerate(latest["evidence"], start=1):
            with st.expander(f"[{number}] {ev['kind']} · 거리 {ev['distance']:.2f}"):
                st.text(ev.get("text", ev["id"]))

        # 그 전 질문들은 접어 둔다
        if len(f8_list) > 1:
            with st.expander(f"이전 F8 질문 {len(f8_list) - 1}개"):
                for item in reversed(f8_list[-10:-1]):
                    st.markdown(f"**Q. {item['question']}**  ({item['time']})")
                    st.write(item["answer"])
                    st.divider()
        st.divider()

    show_f8_history()

    # ④ 이전 대화 기록 출력
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.write(message["content"])
            if message.get("evidence"):
                with st.expander("근거 보기"):
                    for number, ev in enumerate(message["evidence"], start=1):
                        st.markdown(f"**[{number}] {ev['kind']} · {ev['id']} · 거리 {ev['distance']:.2f}**")
                        st.text(ev["text"])

    # ⑤ 질문 입력 → 검색 → 답변
    question = st.chat_input("질문을 입력하세요. 예) 연금술사 NPC는 어떤 조건에서 이야기가 달라지나?")
    if question:
        if st.session_state.db is None:
            st.warning("먼저 자료를 학습하세요.")
        else:
            st.chat_message("user").write(question)
            st.session_state.messages.append({"role": "user", "content": question})

            try:
                with st.spinner("근거를 찾고 답변을 만드는 중..."):
                    answer, evidence = rag_tools.answer_question(st.session_state.db, question)
            except Exception as error:
                answer, evidence = f"오류: {error}\nOllama가 켜져 있는지 확인하세요.", []

            # 화면에 보여줄 근거 정보 정리
            evidence_list = []
            for doc, score in evidence:
                evidence_list.append({"kind": doc.metadata.get("kind"), "id": doc.metadata.get("id"),
                                      "distance": score, "text": doc.page_content})

            with st.chat_message("assistant"):
                st.write(answer)
                if evidence_list:
                    with st.expander("근거 보기"):
                        for number, ev in enumerate(evidence_list, start=1):
                            st.markdown(f"**[{number}] {ev['kind']} · {ev['id']} · 거리 {ev['distance']:.2f}**")
                            st.text(ev["text"])

            st.session_state.messages.append({"role": "assistant", "content": answer, "evidence": evidence_list})
            rag_tools.save_answer(question, answer, evidence)     # 게임 위 답변 창에도 표시


# ============================================================
# 메뉴 2. 데미지 계산기
# ============================================================
else:
    st.title("⚔️ 데미지 계산기")
    st.caption("SERES ONLINE 시스템 가이드(2026.11.18) 공식으로 계산. 기본값은 모의 예시값")
    me = EXAMPLE_ME
    mob = EXAMPLE_MOB

    st.subheader("내 캐릭터")
    col1, col2, col3 = st.columns(3)
    weapon = col1.selectbox("무기 종류", WEAPONS, index=WEAPONS.index(me["weapon"]))
    level = col2.number_input("내 레벨", 1, 300, me["level"])
    attack_bonus = col3.number_input("추가 공격력 합", 0.0, 1e9, float(me["attack_bonus"]))

    st.write("**스탯** (투자 = 직접 찍은 포인트, 장비 = 장비·각인 고정값, 코어 = 코어·음식·비약)")
    invested, gear, core = {}, {}, {}
    col1, col2, col3 = st.columns(3)
    for stat in ["str", "dex", "int"]:
        invested[stat] = col1.number_input(f"투자 {stat.upper()}", 0.0, 1e7, float(me["invested"][stat]))
        gear[stat] = col2.number_input(f"장비 {stat.upper()}", 0.0, 1e7, float(me["gear"][stat]))
        core[stat] = col3.number_input(f"코어·음식·비약 {stat.upper()}", 0.0, 1e7, float(me["core"][stat]))

    col1, col2, col3, col4 = st.columns(4)
    stat_percent = col1.number_input("스탯 % (직업·각인·요리)", 0.0, 10000.0, float(me["stat_percent"]))
    all_stat_percent = col2.number_input("올스탯 % (투자분만)", 0.0, 10000.0, float(me["all_stat_percent"]))
    damage_percent = col3.number_input("피해 %", 0.0, 10000.0, float(me["damage_percent"]))
    final_percent = col4.number_input("최종 피해 %", 0.0, 10000.0, float(me["final_percent"]))

    col1, col2, col3, col4, col5 = st.columns(5)
    boss_percent = col1.number_input("보스 피해 %", 0.0, 10000.0, float(me["boss_percent"]))
    crit_chance = col2.number_input("추가 치명 확률 %", 0.0, 100.0, float(me["crit_chance"]))
    crit_damage = col3.number_input("추가 치명 피해 %", 0.0, 10000.0, float(me["crit_damage"]))
    pen_flat = col4.number_input("고정 관통", 0.0, 1e6, float(me["pen_flat"]))
    pen_percent = col5.number_input("% 관통", 0.0, 100.0, float(me["pen_percent"]))

    st.subheader("몬스터")
    col1, col2, col3, col4 = st.columns(4)
    mob_level = col1.number_input("몬스터 레벨", 1, 300, mob["level"])
    flat_def = col2.number_input("고정 방어", 0.0, 1e6, float(mob["flat_def"]))
    percent_def = col3.number_input("% 방어", 0.0, 100.0, float(mob["percent_def"]))
    is_boss = col4.checkbox("보스", mob["boss"])

    observed = st.text_input("(선택) 게임에서 실제로 뜬 데미지 - 여러 개면 쉼표로 구분", "")

    if st.button("계산", type="primary"):
        my_info = {
            "weapon": weapon, "level": level, "invested": invested, "gear": gear, "core": core,
            "stat_percent": stat_percent, "all_stat_percent": all_stat_percent,
            "attack_bonus": attack_bonus, "damage_percent": damage_percent,
            "boss_percent": boss_percent, "final_percent": final_percent,
            "crit_chance": crit_chance, "crit_damage": crit_damage,
            "pen_flat": pen_flat, "pen_percent": pen_percent,
        }
        mob_info = {"level": mob_level, "boss": is_boss, "flat_def": flat_def, "percent_def": percent_def}
        result = calculate_damage(my_info, mob_info)

        col1, col2, col3 = st.columns(3)
        col1.metric("일반 타격 평균", f"{result['일반 평균']:,.0f}")
        col2.metric("치명타 평균", f"{result['치명 평균']:,.0f}", f"치명 확률 {result['치명타 확률(%)']:.1f}%")
        col3.metric("기대 평균 데미지", f"{result['기대 평균']:,.0f}")

        st.write("**계산 과정**")
        table = []
        for name, value in result.items():
            table.append({"항목": name, "값": round(value, 3)})
        st.dataframe(table, hide_index=True)

        # 실제 데미지와 비교 : 계산 범위(일반 최소 ~ 치명 최대) 안에 들어오는지 확인
        if observed.strip():
            numbers = []
            for part in observed.split(","):
                part = part.strip().replace(" ", "")
                if part:
                    try:
                        numbers.append(float(part))
                    except ValueError:
                        st.warning(f"'{part}'는 숫자가 아니라서 뺐습니다.")
            low, high = result["일반 최소"], result["치명 최대"]
            inside = 0
            for n in numbers:
                if low <= n <= high:
                    inside += 1
            st.info(f"실제 데미지 {len(numbers)}개 중 {inside}개가 계산 범위({low:,.0f} ~ {high:,.0f}) 안에 있습니다.")
