"""웹 앱 버전 (Streamlit).

실행:  streamlit run app.py   → 브라우저에서 http://localhost:8501 이 열립니다.
"""
import os

import anthropic
import streamlit as st

from config import Settings
from leader import Orchestrator

st.set_page_config(page_title="AI 오케스트라", page_icon="🎼", layout="wide")
st.title("🎼 AI 오케스트라")
st.caption("👔 팀장 클로드  ·  🔎 조사 담당 제미나이  ·  🎨 이미지 담당 GPT")

# ---- 사이드바: 키와 모델 설정 ----
defaults = Settings()
with st.sidebar:
    st.header("⚙️ 설정")
    st.write("`.env` 파일에 키가 있으면 비워둬도 됩니다.")
    anthropic_key = st.text_input("Claude API 키", type="password", value=defaults.anthropic_api_key)
    gemini_key = st.text_input("Gemini API 키", type="password", value=defaults.gemini_api_key)
    openai_key = st.text_input("OpenAI API 키", type="password", value=defaults.openai_api_key)
    with st.expander("모델 이름 (고급)"):
        claude_model = st.text_input("팀장 모델", defaults.claude_model)
        gemini_model = st.text_input("조사 모델", defaults.gemini_model)
        image_model = st.text_input("이미지 모델", defaults.openai_image_model)
        max_steps = st.slider("팀장이 일을 시키는 최대 횟수", 1, 15, defaults.max_steps)

settings = Settings(
    # 복사할 때 딸려 온 앞뒤 공백·줄바꿈을 지웁니다 (인증 오류의 흔한 원인)
    anthropic_api_key=anthropic_key.strip(), gemini_api_key=gemini_key.strip(),
    openai_api_key=openai_key.strip(),
    claude_model=claude_model, gemini_model=gemini_model, openai_image_model=image_model,
    max_steps=max_steps,
)

# ---- 입력 ----
examples = [
    "2026년 국내 전기차 시장 동향을 조사하고, 블로그 썸네일 이미지도 만들어줘",
    "제주도 3박4일 가족 여행 코스를 조사하고, 여행 포스터를 만들어줘",
    "생성형 AI가 초등 교육에 쓰이는 사례를 조사해서 요약해줘",
]
pick = st.selectbox("예시 (선택하면 아래에 채워져요)", ["직접 입력"] + examples)
task = st.text_area("팀장에게 맡길 일", value="" if pick == "직접 입력" else pick, height=100)

if st.button("🚀 시작", type="primary", disabled=not task.strip()):
    if missing := settings.missing_keys():
        st.error(f"API 키가 없습니다: {', '.join(missing)}")
        st.stop()
    if not settings.anthropic_api_key.startswith("sk-ant-api"):
        st.warning("Claude 키가 'sk-ant-api'로 시작하지 않아요. console.anthropic.com 에서 만든 API 키인지 확인하세요.")

    images = []
    with st.status("팀이 일하는 중…", expanded=True) as status:
        try:
            for ev in Orchestrator(settings).run(task):
                if ev["type"] == "leader":
                    st.markdown(f"**👔 팀장:** {ev['text']}")
                elif ev["type"] == "delegate":
                    icon = "🔎" if "제미나이" in ev["worker"] else "🎨"
                    detail = ev["args"].get("question") or ev["args"].get("prompt")
                    st.markdown(f"{icon} **{ev['worker']}** 에게 지시 → {detail}")
                elif ev["type"] == "result":
                    r = ev["result"]
                    if ev["is_error"]:
                        st.error(f"{ev['worker']} 실패: {r['error']}")
                    elif "path" in r:
                        images.append(r["path"])
                        st.image(r["path"], width=320, caption="GPT가 만든 이미지")
                    else:
                        with st.expander(f"✅ {ev['worker']} 조사 결과 보기"):
                            st.markdown(r["answer"])
                            for s in r["sources"]:
                                st.markdown(f"- [{s['title']}]({s['url']})")
                elif ev["type"] == "final":
                    final = ev
            status.update(label="완료!", state="complete", expanded=False)
        except anthropic.AuthenticationError:
            status.update(label="Claude 키 인증 실패", state="error")
            st.error(
                "Claude API 키가 거부됐어요(401). 확인할 것:\n"
                "1) console.anthropic.com → API Keys 에서 만든 키인지 (claude.ai 구독과 별개예요)\n"
                "2) 'sk-ant-api03-…' 전체를 빠짐없이 복사했는지\n"
                "3) 키를 삭제(비활성화)하지 않았는지 — 애매하면 새 키를 만들어 넣어 보세요"
            )
            st.stop()
        except Exception as e:  # noqa: BLE001
            status.update(label="오류가 났어요", state="error")
            st.exception(e)
            st.stop()

    st.subheader("📋 최종 보고서")
    st.markdown(final["text"])
    if images:
        st.subheader("🖼️ 만든 이미지")
        cols = st.columns(min(len(images), 3))
        for i, p in enumerate(images):
            with cols[i % len(cols)]:
                st.image(p)
                with open(p, "rb") as f:
                    st.download_button("이미지 저장", f, file_name=os.path.basename(p), key=p)
    st.download_button("보고서(.md) 저장", final["text"], file_name=os.path.basename(final["report_path"]))
