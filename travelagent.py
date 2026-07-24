import os
import requests
import datetime
from typing import TypedDict, Optional, List, Dict
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import StateGraph, END

# .env 로드
load_dotenv()

# 1. PlannerState 정의
class PlannerState(TypedDict):
    user_input: str
    destination: str        # 예: 대만 타이베이, 홍콩/마카오, 상하이 등
    trip_days: int          # 여행 기간 (일수)
    travelers_info: str     # 인원 및 연령대 (예: 5060 부부 2명)
    budget_per_person: int  # 1인당 예산 (만원 단위)
    next_agent: Optional[str]
    plan_result: Optional[str]
    news_result: Optional[str]
    safety_result: Optional[str]
    final_answer: Optional[str]

# LLM 설정 (gpt-4o-mini)
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.7)

# --- Supervisor 노드 ---
def supervisor_node(state: PlannerState) -> PlannerState:
    """사용자의 요청을 분석하여 알맞은 여행 전문 에이전트로 라우팅합니다."""
    prompt = ChatPromptTemplate.from_template(
        """당신은 중화권 럭셔리 여행 전문 플래너 시스템의 라우터입니다.
사용자의 요청을 분석하여 [plan, news, safety] 중 하나만 정확히 단어로 반환하세요.

사용자 요청: {user_input}

응답 규칙:
- 코스 짜기, 일정 추천, 맛집/숙소 추천, 예산 배분, 이동 동선 -> plan
- 현지 최신 이슈, 날씨, 축제, 최신 트렌드/SNS 후기 소식 -> news
- 병원/응급실 위치, 여권 분실 대응, 치안/안전 수칙, 긴급 연락처 -> safety
"""
    )
    chain = prompt | llm
    response = chain.invoke({"user_input": state["user_input"]})
    intent = response.content.strip().lower()

    if "plan" in intent:
        next_agent = "plan_agent"
    elif "news" in intent:
        next_agent = "news_agent"
    elif "safety" in intent or "안전" in intent or "병원" in intent:
        next_agent = "safety_agent"
    else:
        next_agent = "plan_agent"

    return {"next_agent": next_agent}


# --- Sub-Agent 노드 ---
def plan_agent_node(state: PlannerState) -> PlannerState:
    """5060 중장년 럭셔리 힐링 여행 전문 플래너"""
    today_str = datetime.date.today().strftime("%Y-%m-%d")
    
    prompt = ChatPromptTemplate.from_template(
        """당신은 10년 경력의 중화권(대만, 홍콩, 마카오, 중국 본토) 전문 여행 플래너입니다.
5060 중장년 세대의 럭셔리 힐링 여행에 강점이 있으며, 오늘 날짜는 **{today_date}**입니다.

[선호도 및 작성 원칙]
1. **우선순위**: 1) 안전 및 보안 2) 프리미엄 미식 3) 탁월한 경관 및 힐링 컨텐츠
2. **이동 효율성**: 걷는 거리를 최소화하고, 택시/차량 진입이 용이한 곳 위주로 동선 설계
3. **미식 기준**: 식사는 인당 최소 6만원 이상(고급 레스토랑, 현지 고위층/파인다이닝, SNS 인정 맛집)
4. **명소**: 흔한 패키지 코스가 아닌 현지인들이 분위기 낼 때 찾는 숨은 명소/고급 힐링 스팟 포함
5. **예산 배분**: 숙박, 식비, 교통(택시/단독차량), 관광/체험 예산을 구체적으로 명시

[고객 여행 정보]
- 여행지: {destination}
- 여행 기간: {trip_days}일
- 동반자 정보: {travelers_info}
- 1인당 예산: 약 {budget_per_person}만원
- 고객 요청사항: {user_input}

위 조건을 바탕으로 5060 고객이 감동할 만한 실용적이고 고급스러운 일별 여행 일정과 예산 배분을 제안해 주세요.
"""
    )
    chain = prompt | llm
    res = chain.invoke({
        "today_date": today_str,
        "destination": state.get("destination", "대만 타이베이"),
        "trip_days": state.get("trip_days", 3),
        "travelers_info": state.get("travelers_info", "5060 부부 2명"),
        "budget_per_person": state.get("budget_per_person", 200),
        "user_input": state.get("user_input", "")
    })
    return {"plan_result": res.content}


def news_agent_node(state: PlannerState) -> PlannerState:
    """여행지 최신 뉴스 및 현지 이슈 검색"""
    api_key = os.getenv("NEWSDATA_API_KEY")
    destination = state.get("destination", "대만")
    
    if not api_key:
        return {"news_result": "NEWSDATA_API_KEY가 설정되지 않았습니다."}

    query = f"{destination} 여행"
    url = f"https://newsdata.io/api/1/news?apikey={api_key}&q={query}&language=ko"
    
    try:
        response = requests.get(url, timeout=10)
        data = response.json()
        
        if data.get("status") == "success" and data.get("results"):
            articles = data["results"][:3]
            news_text = f"### ✈️ [{destination}] 최신 여행 및 현지 소식\n\n"
            for art in articles:
                title = art.get("title", "제목 없음")
                link = art.get("link", "#")
                desc = art.get("description", "요약 내용이 없습니다.") or "요약 내용이 없습니다."
                news_text += f"- **[{title}]({link})**\n  {desc[:120]}...\n\n"
        else:
            news_text = f"'{destination}' 관련 검색된 최신 이슈 뉴스가 없습니다."
    except Exception as e:
        news_text = f"뉴스 검색 중 오류가 발생했습니다: {str(e)}"

    return {"news_result": news_text}


def safety_agent_node(state: PlannerState) -> PlannerState:
    """안전 및 응급상황 전담 에이전트"""
    prompt = ChatPromptTemplate.from_template(
        """당신은 중화권 전문 리스크 관리 및 안전 컨설턴트입니다.
5060 중장년층 여행객을 위한 비상상황 대비 가이드를 작성하세요.

- 여행지: {destination}
- 질문 내용: {user_input}

[필수 안내 사항]
1. 현지 대사관/영사관 연락처 및 비상 대처 법 (여권 분실, 소매치기 등)
2. 여행지 내 대형 종합병원 / 통역 지원 응급실 위치 및 이용 팁
3. 5060 여행객이 주의해야 할 현지 치안 및 건강/안전 유의사항
"""
    )
    chain = prompt | llm
    res = chain.invoke({
        "destination": state.get("destination", "중화권"),
        "user_input": state.get("user_input", "")
    })
    return {"safety_result": res.content}


def final_node(state: PlannerState) -> PlannerState:
    if state.get("plan_result"):
        final_ans = state["plan_result"]
    elif state.get("news_result"):
        final_ans = state["news_result"]
    elif state.get("safety_result"):
        final_ans = state["safety_result"]
    else:
        final_ans = "요청 처리 중 오류가 발생했습니다."
        
    return {"final_answer": final_ans}


# --- LangGraph 구성 ---
def route_supervisor(state: PlannerState) -> str:
    return state.get("next_agent", "plan_agent")

workflow = StateGraph(PlannerState)

workflow.add_node("supervisor", supervisor_node)
workflow.add_node("plan_agent", plan_agent_node)
workflow.add_node("news_agent", news_agent_node)
workflow.add_node("safety_agent", safety_agent_node)
workflow.add_node("final_node", final_node)

workflow.set_entry_point("supervisor")

workflow.add_conditional_edges(
    "supervisor",
    route_supervisor,
    {
        "plan_agent": "plan_agent",
        "news_agent": "news_agent",
        "safety_agent": "safety_agent"
    }
)

workflow.add_edge("plan_agent", "final_node")
workflow.add_edge("news_agent", "final_node")
workflow.add_edge("safety_agent", "final_node")
workflow.add_edge("final_node", END)

app_graph = workflow.compile()


# --- 외부 호출 함수 ---
def run_planner(user_input: str, destination: str, trip_days: int, travelers_info: str, budget_per_person: int) -> str:
    initial_state: PlannerState = {
        "user_input": user_input,
        "destination": destination,
        "trip_days": trip_days,
        "travelers_info": travelers_info,
        "budget_per_person": budget_per_person,
        "next_agent": None,
        "plan_result": None,
        "news_result": None,
        "safety_result": None,
        "final_answer": None
    }
    
    result = app_graph.invoke(initial_state)
    return result.get("final_answer", "응답을 생성하지 못했습니다.")