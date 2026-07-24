import os
import datetime
import streamlit as st
from fpdf import FPDF
from travelagent import run_planner

st.set_page_config(page_title="중화권 럭셔리 힐링 여행 플래너", page_icon="🏮", layout="wide")

# --- PDF 생성 클래스 및 함수 (한글 유니코드 폰트 완벽 지원) ---
def create_pdf(title, content):
    pdf = FPDF()
    pdf.add_page()
    
    # Windows 기본 한글 폰트(맑은 고딕) 경로
    font_path = "C:\\Windows\\Fonts\\malgun.ttf"
    
    if os.path.exists(font_path):
        # fpdf2에서 한글 유니코드를 지원하도록 폰트 등록
        pdf.add_font("Malgun", "", font_path)
        pdf.set_font("Malgun", size=11)
    else:
        # 폰트 파일이 없을 경우 예외 처리
        raise FileNotFoundError("시스템에서 '맑은 고딕(malgun.ttf)' 폰트를 찾을 수 없습니다.")

    # 타이틀 작성
    pdf.set_font("Malgun", size=16)
    pdf.cell(0, 10, title, ln=True, align="C")
    pdf.ln(10)
    
    # 본문 작성
    pdf.set_font("Malgun", size=10)
    
    # 마크다운 특수기호 제거 및 가독성 정리
    clean_content = content.replace("**", "").replace("###", "").replace("##", "").replace("#", "")
    
    # 본문 출력 (multi_cell을 통해 자동 줄바꿈)
    pdf.multi_cell(0, 7, clean_content)
    
    return bytes(pdf.output())

st.title("🏮 중화권 5060 럭셔리 힐링 여행 컨설팅")
st.caption("10년 경력 프리미엄 여행 플래너 & LangGraph 기반 AI 세이프티 맞춤 서비스")

# --- 사이드바 설정 ---
with st.sidebar:
    st.header("✈️ 여행 조건 설정")
    
    destination = st.selectbox(
        "목적지 선택",
        ["대만 (타이베이/베이터우 온천)", "홍콩 & 마카오", "중국 상하이 & 소주/항주", "중국 청두 & 칭다오", "중국 하이난 (휴양)"],
        key="destination_input"
    )
    trip_days = st.number_input("여행 기간 (일)", min_value=1, max_value=14, value=4, step=1, key="days_input")
    travelers_info = st.text_input("동반자 및 인원", value="5060 부부 2명", key="travelers_input")
    budget_per_person = st.slider("1인당 총 예산 (만원)", min_value=100, max_value=1000, value=250, step=50, key="budget_input")
    
    st.divider()
    st.markdown("### 🛡️ 럭셔리 플래너의 3대 핵심 원칙")
    st.markdown("1. **안전 최우선**: 응급실, 치안, 여권 분실 대비")
    st.markdown("2. **프리미엄 미식**: 인당 6만원 이상 고급 가스트로노미")
    st.markdown("3. **편안한 동선**: 차량/택시 이용 최적화 & 힐링 스팟")

# --- 세션 상태 초기화 ---
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "안녕하세요! 중화권 럭셔리 힐링 여행 전문 플래너입니다.\n안전하고 품격 있는 여행 코스 설계, 인당 6만 원 이상의 고급 미식 레스토랑 추천, 응급상황 대처법까지 무엇이든 편하게 물어보세요."}
    ]

# --- 대화 기록 출력 ---
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# --- 사용자 입력 및 응답 생성 ---
if prompt := st.chat_input("예: '3박 4일 일정으로 온천 포함해서 짜줘'"):
    st.chat_message("user").markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    with st.chat_message("assistant"):
        with st.spinner("전문 플래너가 럭셔리 동선과 안전 정보를 확인 중입니다..."):
            response = run_planner(
                user_input=prompt,
                destination=st.session_state.destination_input,
                trip_days=st.session_state.days_input,
                travelers_info=st.session_state.travelers_input,
                budget_per_person=st.session_state.budget_input
            )
            st.markdown(response)
            
            st.divider()
            st.subheader("📥 작성된 여행 계획 다운로드")
            
            # 1. PDF 파일 다운로드 버튼 생성
            pdf_title = f"[{st.session_state.destination_input}] {st.session_state.days_input}일 럭셔리 힐링 여행 플랜"
            try:
                pdf_bytes = create_pdf(pdf_title, response)
                st.download_button(
                    label="📄 PDF 파일로 다운로드",
                    data=pdf_bytes,
                    file_name=f"travel_plan_{datetime.date.today()}.pdf",
                    mime="application/pdf"
                )
            except Exception as e:
                st.error(f"PDF 생성 중 오류가 발생했습니다: {e}")

            # 2. 텍스트 / 마크다운 파일 다운로드
            st.download_button(
                label="📝 텍스트(TXT) 문서로 저장",
                data=f"{pdf_title}\n\n{response}",
                file_name=f"travel_plan_{datetime.date.today()}.txt",
                mime="text/plain"
            )

    st.session_state.messages.append({"role": "assistant", "content": response})