"""팀원들: 제미나이(조사 담당)와 GPT(이미지 담당).

각 함수는 '일 하나'를 받아서 결과를 돌려주는 단순한 함수입니다.
팀장(클로드)이 이 함수들을 '도구(tool)'로 호출합니다.
"""
import base64
import os
import time

from google import genai
from google.genai import types
from openai import OpenAI

from config import Settings


def gemini_research(question: str, settings: Settings) -> dict:
    """제미나이에게 구글 검색을 켜고 조사를 시킵니다. 답변과 출처 목록을 돌려줍니다."""
    client = genai.Client(api_key=settings.gemini_api_key)
    prompt = (
        "당신은 리서치 전문가입니다. 아래 질문을 웹 검색으로 조사해서 "
        "핵심 사실, 수치, 날짜를 정리해 주세요. 확실하지 않은 내용은 '불확실'이라고 표시하세요.\n\n"
        f"질문: {question}"
    )
    response = client.models.generate_content(
        model=settings.gemini_model,
        contents=prompt,
        config=types.GenerateContentConfig(
            tools=[types.Tool(google_search=types.GoogleSearch())],  # 구글 검색 켜기
        ),
    )

    sources = []
    try:
        chunks = response.candidates[0].grounding_metadata.grounding_chunks or []
        for c in chunks:
            if c.web and c.web.uri:
                sources.append({"title": c.web.title or c.web.uri, "url": c.web.uri})
    except (AttributeError, IndexError, TypeError):
        pass  # 검색을 안 했거나 출처 정보가 없는 경우

    return {"answer": response.text or "", "sources": sources}


def gpt_image(prompt: str, settings: Settings, size: str = "1024x1024") -> dict:
    """GPT 이미지 모델로 그림을 만들고 PNG 파일로 저장합니다."""
    client = OpenAI(api_key=settings.openai_api_key)
    result = client.images.generate(
        model=settings.openai_image_model,
        prompt=prompt,
        size=size,
    )
    image_bytes = base64.b64decode(result.data[0].b64_json)

    os.makedirs(settings.output_dir, exist_ok=True)
    path = os.path.join(settings.output_dir, f"image_{int(time.time() * 1000)}.png")
    with open(path, "wb") as f:
        f.write(image_bytes)
    return {"path": path, "prompt": prompt, "size": size}
