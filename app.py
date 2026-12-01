import time
import uuid
import streamlit as st
from backend import get_ai_response, MAX_QUERY_LENGTH

# 1. 페이지 기본 설정
st.set_page_config(
    page_title="CKU 스마트 가이드",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# [방어 4] F5 새로고침 시에도 대화 상태를 복원하기 위한 서버 메모리 저장소
@st.cache_resource
def get_session_store() -> dict:
    return {}

session_store = get_session_store()

# URL 쿼리 파라미터에서 세션 ID(sid) 확인 또는 신규 발급
if "sid" not in st.query_params:
    st.query_params["sid"] = uuid.uuid4().hex[:10]
sid = st.query_params["sid"]

# 저장된 세션 데이터가 있으면 복원, 없으면 초기값 생성
if sid not in session_store:
    session_store[sid] = {
        "question_input": "일반 공과 대학생의 졸업 요건에 대해 알려줘",
        "category_select": "학사",
        "submitted": False,
        "ai_response": None,
        "last_category": "",
        "last_submit_time": 0.0,
        "last_submitted_query": ""
    }

saved_state = session_store[sid]

# 2. Streamlit 세션 상태 초기화 (F5 복원 데이터 연동)
if "question_input" not in st.session_state:
    st.session_state.question_input = saved_state["question_input"]
if "category_select" not in st.session_state:
    st.session_state.category_select = saved_state["category_select"]
if "submitted" not in st.session_state:
    st.session_state.submitted = saved_state["submitted"]
if "ai_response" not in st.session_state:
    st.session_state.ai_response = saved_state["ai_response"]
if "last_category" not in st.session_state:
    st.session_state.last_category = saved_state["last_category"]
if "is_processing" not in st.session_state:
    st.session_state.is_processing = False
if "trigger_api" not in st.session_state:
    st.session_state.trigger_api = False


def sync_to_store():
    """현재 상태를 F5 복원용 저장소에 동기화"""
    session_store[sid].update({
        "question_input": st.session_state.question_input,
        "category_select": st.session_state.category_select,
        "submitted": st.session_state.submitted,
        "ai_response": st.session_state.ai_response,
        "last_category": st.session_state.last_category,
    })


def set_recommended_question(question_text: str, category: str):
    if not st.session_state.is_processing:
        st.session_state.question_input = question_text
        st.session_state.category_select = category
        sync_to_store()


# [방어 4] 버튼 클릭 즉시 실행되어 2번째·3번째 광클을 원천 차단하는 콜백
def on_submit_click():
    if not st.session_state.is_processing:
        st.session_state.is_processing = True
        st.session_state.trigger_api = True


# 3. 커스텀 CSS
st.markdown("""
<style>
    .main-banner {
        background: linear-gradient(135deg, #e6eff7 0%, #dce8f3 100%);
        border: 1px solid #d0dfec; border-radius: 14px; padding: 24px 32px;
        display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px;
    }
    .banner-left { display: flex; align-items: center; gap: 18px; }
    .banner-title { font-size: 28px; font-weight: 800; color: #16324f; margin: 0; line-height: 1.2; }
    .banner-subtitle { font-size: 14px; color: #4a607a; margin: 6px 0 0 0; }
    .univ-badge {
        background-color: #ffffff; color: #1e4b7a; border: 1px solid #c5d6e6;
        border-radius: 999px; padding: 6px 16px; font-size: 11px; font-weight: 700;
        letter-spacing: 0.5px; white-space: nowrap;
    }
    .section-kicker { font-size: 12px; font-weight: 700; color: #6c8299; letter-spacing: 0.8px; margin-bottom: 2px; }
    .section-title { font-size: 18px; font-weight: 700; color: #1e293b; margin: 0 0 4px 0; }
    .section-desc { font-size: 14px; color: #64748b; margin-bottom: 14px; }
    .sidebar-brand { display: flex; align-items: center; gap: 12px; padding: 8px 0 12px 0; }
    .sidebar-brand-title { font-size: 15px; font-weight: 800; color: #0f3d68; margin: 0; }
    .sidebar-brand-sub { font-size: 11px; color: #64748b; margin: 0; }
    .sidebar-info-card {
        background-color: #e8eff7; border: 1px solid #d5e1ee;
        border-radius: 12px; padding: 16px; margin-top: 8px;
    }
    .info-item { margin-bottom: 14px; }
    .info-item:last-child { margin-bottom: 0; }
    .info-item-title { font-size: 13px; font-weight: 700; color: #1e3a5f; margin-bottom: 2px; }
    .info-item-desc { font-size: 12px; color: #52677d; }
    div.stButton > button[kind="secondary"] {
        border-radius: 999px; border: 1px solid #dce3ec; background-color: #ffffff;
        color: #334155; font-size: 13px; padding: 6px 14px; transition: all 0.2s ease;
    }
    div.stButton > button[kind="secondary"]:hover {
        border-color: #1e4b7a; color: #1e4b7a; background-color: #f8fafc;
    }
    .result-placeholder-box {
        border: 1.5px dashed #cbd5e1; background-color: #f8fafc; border-radius: 10px;
        padding: 20px; color: #64748b; font-size: 14px; line-height: 1.6; margin-top: 8px;
    }
    .footer-text { font-size: 12px; color: #94a3b8; margin-top: 24px; }
</style>
""", unsafe_allow_html=True)

LOGO_SVG_LARGE = """
<svg width="54" height="54" viewBox="0 0 60 60" fill="none" xmlns="http://www.w3.org/2000/svg">
  <circle cx="30" cy="30" r="28" fill="#0A4D68" stroke="#FFFFFF" stroke-width="2"/>
  <circle cx="30" cy="30" r="22" stroke="#7CC6FE" stroke-width="1.5" stroke-dasharray="3 2"/>
  <path d="M20 22H40V32C40 38 30 43 30 43C30 43 20 38 20 32V22Z" fill="#FFFFFF" fill-opacity="0.15" stroke="#FFFFFF" stroke-width="1.8"/>
  <text x="30" y="33" text-anchor="middle" fill="#FFFFFF" font-size="10" font-weight="bold" font-family="sans-serif">CKU</text>
</svg>
"""

LOGO_SVG_SMALL = """
<svg width="36" height="36" viewBox="0 0 60 60" fill="none" xmlns="http://www.w3.org/2000/svg">
  <circle cx="30" cy="30" r="28" fill="#0A4D68"/>
  <path d="M20 22H40V32C40 38 30 43 30 43C30 43 20 38 20 32V22Z" stroke="#FFFFFF" stroke-width="2"/>
  <text x="30" y="33" text-anchor="middle" fill="#FFFFFF" font-size="10" font-weight="bold" font-family="sans-serif">CKU</text>
</svg>
"""

# 4. 좌측 사이드바
with st.sidebar:
    st.markdown(f"""
    <div class="sidebar-brand">
        {LOGO_SVG_SMALL}
        <div>
            <p class="sidebar-brand-title">CKU SMART GUIDE</p>
            <p class="sidebar-brand-sub">가톨릭관동대학교 AI 안내</p>
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.divider()
    st.markdown("**서비스 메뉴**")
    menu = st.radio("서비스 메뉴 선택", ["스마트 가이드", "이용 안내"], label_visibility="collapsed")
    st.divider()
    st.markdown("**안내 분야**")
    st.markdown("""
    <div class="sidebar-info-card">
        <div class="info-item">
            <div class="info-item-title">🏫 시설 안내</div>
            <div class="info-item-desc">도서관, 강의실, 교내 시설</div>
        </div>
        <div class="info-item">
            <div class="info-item-title">📚 학사 안내</div>
            <div class="info-item-desc">학사 일정, 장학금, 수강 정보</div>
        </div>
        <div class="info-item">
            <div class="info-item-title">🍽️ 식단 안내</div>
            <div class="info-item-desc">학생식당 및 교내 식단</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.caption("정보가 확인되지 않는 경우 임의로 답변하지 않고 안내합니다.")

# 5. 메인 화면
st.markdown(f"""
<div class="main-banner">
    <div class="banner-left">
        {LOGO_SVG_LARGE}
        <div>
            <h1 class="banner-title">CKU 스마트 가이드</h1>
            <p class="banner-subtitle">가톨릭관동대학교 학교생활 정보를 쉽고 빠르게 찾아보세요.</p>
        </div>
    </div>
    <div class="univ-badge">CATHOLIC KWANDONG UNIVERSITY</div>
</div>
""", unsafe_allow_html=True)

if menu == "스마트 가이드":
    st.markdown("""
    <div class="section-kicker">CAMPUS INFORMATION</div>
    <div class="section-title">무엇이 궁금하신가요?</div>
    <div class="section-desc">안내 분야를 선택하고 질문을 입력해 주세요. 추천 질문을 눌러 빠르게 시작할 수도 있습니다.</div>
    """, unsafe_allow_html=True)

    with st.container(border=True):
        col1, col2 = st.columns([1, 2], gap="medium")
        with col1:
            selected_category = st.selectbox(
                "질문 분야",
                options=["시설", "학사", "식단", "교통/기타"],
                key="category_select",
                disabled=st.session_state.is_processing,
                on_change=sync_to_store,
                help="질문하고자 하는 학교생활 분야를 선택하세요."
            )
            st.caption("질문 분야를 선택하면 관련 안내에 집중할 수 있습니다.")
        with col2:
            # [방어 2] max_chars=500 적용으로 UI 레벨 대용량 붙여넣기 1차 차단
            user_question = st.text_area(
                f"질문 내용 (최대 {MAX_QUERY_LENGTH}자)",
                key="question_input",
                height=110,
                max_chars=MAX_QUERY_LENGTH,
                disabled=st.session_state.is_processing,
                on_change=sync_to_store,
                placeholder="궁금한 내용을 입력해 주세요."
            )

        # [방어 4] 처리 중일 때 버튼 비활성화 및 텍스트 변경으로 3회 광클 차단
        btn_label = "⏳ 답변 생성 중입니다... 잠시만 기다려 주세요" if st.session_state.is_processing else "🔍 질문 제출하기"
        st.button(
            btn_label,
            type="primary",
            use_container_width=True,
            disabled=st.session_state.is_processing,
            on_click=on_submit_click
        )

        # 실제 API 호출 실행 블록 (단 1회만 트리거됨)
        if st.session_state.trigger_api:
            st.session_state.trigger_api = False
            try:
                now = time.time()
                is_duplicate_spam = (
                    user_question.strip() == saved_state["last_submitted_query"]
                    and (now - saved_state["last_submit_time"]) < 3.0
                )

                if is_duplicate_spam:
                    st.warning("⚠️ 동일한 질문이 연속으로 요청되었습니다. 잠시 후 다시 시도해 주세요.")
                else:
                    with st.spinner("가톨릭관동대학교 AI 도우미가 안전하게 답변을 생성하고 있습니다..."):
                        answer = get_ai_response(selected_category, user_question)
                        st.session_state.ai_response = answer
                        st.session_state.last_category = selected_category
                        st.session_state.submitted = True

                        # F5 복원 및 중복 호출 방지 기록 업데이트
                        saved_state["last_submit_time"] = time.time()
                        saved_state["last_submitted_query"] = user_question.strip()
                        sync_to_store()
            finally:
                # 성공·실패 여부와 관계없이 반드시 잠금 해제 후 화면 갱신
                st.session_state.is_processing = False
                st.rerun()

        st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
        st.markdown("**추천 질문**")
        st.caption("버튼을 누르면 질문 입력창에 예시 문장이 자동으로 입력됩니다.")

        rec_cols = st.columns(4)
        recommendations = [
            ("📚 도서관 운영시간", "중앙도서관 열람실 및 자료실 운영시간을 알려줘", "시설"),
            ("🍽️ 오늘 학식 메뉴", "오늘 학생식당 메뉴를 알려줘", "식단"),
            ("🎓 장학금 기준", "성적우수 장학금 신청 기준과 조건이 궁금해", "학사"),
            ("🚌 셔틀버스 안내", "교내 및 시내 셔틀버스 시간표와 탑승 위치를 알려줘", "교통/기타"),
        ]
        for idx, (btn_label_rec, q_text, cat) in enumerate(recommendations):
            with rec_cols[idx]:
                st.button(
                    btn_label_rec,
                    key=f"rec_btn_{idx}",
                    use_container_width=True,
                    disabled=st.session_state.is_processing,
                    on_click=set_recommended_question,
                    args=(q_text, cat)
                )

    if st.session_state.submitted:
        st.info(f"안내가 완료되었습니다. 선택 분야: {st.session_state.last_category}")

    with st.container(border=True):
        st.markdown("💡 **안내 결과**")
        if st.session_state.ai_response:
            with st.container(border=True):
                st.markdown(st.session_state.ai_response)
        else:
            st.markdown("""
            <div class="result-placeholder-box">
                질문을 제출하면 안내 결과가 이 영역에 표시됩니다.<br>
                분야를 선택하고 질문을 입력한 뒤 '질문 제출하기' 버튼을 눌러주세요.
            </div>
            """, unsafe_allow_html=True)

else:
    with st.container(border=True):
        st.subheader("📌 CKU 스마트 가이드 이용 안내")
        st.write("1. 좌측 메뉴 또는 상단 **질문 분야**에서 원하는 카테고리를 선택합니다.")
        st.write("2. **질문 내용** 입력창에 500자 이내로 궁금한 사항을 작성하거나 **추천 질문** 버튼을 클릭합니다.")
        st.write("3. **질문 제출하기** 버튼을 누르면 AI가 5줄 핵심 요약으로 답변을 제공합니다.")

st.markdown(
    '<div class="footer-text">CKU 스마트 가이드 | 가톨릭관동대학교 학생을 위한 AI 안내 서비스</div>',
    unsafe_allow_html=True
)