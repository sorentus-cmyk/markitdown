"""팀장: 클로드.

클로드는 사용자의 요청을 받아 계획을 세우고, 필요하면
  - research  도구 → 제미나이에게 조사 지시
  - make_image 도구 → GPT에게 이미지 제작 지시
를 호출합니다. 결과를 받아 검토한 뒤 최종 보고서를 씁니다.

run() 은 진행 상황을 '이벤트'로 하나씩 내보내므로(yield),
터미널(cli.py)이든 앱(app.py)이든 같은 코드로 화면에 보여줄 수 있습니다.
"""
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Iterator

import anthropic

from config import Settings
from workers import gemini_research, gpt_image

SYSTEM_PROMPT = """당신은 AI 팀의 팀장입니다. 팀원은 둘입니다.
- 제미나이(research 도구): 웹 검색 기반 조사 전문가. 최신 정보, 수치, 사실 확인이 필요할 때 시킵니다.
- GPT(make_image 도구): 이미지 제작 전문가. 그림, 썸네일, 일러스트, 포스터가 필요할 때 시킵니다.

일하는 방식:
1. 먼저 요청을 이해하고 짧게 계획을 세워 말합니다.
2. 필요한 일만 팀원에게 맡깁니다. 서로 관련 없는 일은 한 번에 동시에 맡겨도 됩니다.
3. 팀원 결과를 비판적으로 검토합니다. 부족하거나 앞뒤가 안 맞으면 다시 시킵니다.
4. 이미지 프롬프트는 영어로, 구체적으로(주제, 스타일, 구도, 색감) 작성합니다.
5. 마지막에 한국어로 최종 보고서를 마크다운으로 씁니다. 조사 내용에는 출처를 붙이고,
   만든 이미지는 파일 경로를 적습니다. 확인되지 않은 내용은 확인되지 않았다고 밝힙니다."""

TOOLS = [
    {
        "name": "research",
        "description": "제미나이(조사 담당)에게 웹 검색 기반 조사를 맡깁니다. 답변과 출처 URL을 돌려받습니다.",
        "input_schema": {
            "type": "object",
            "properties": {
                "question": {"type": "string", "description": "조사할 구체적인 질문"},
            },
            "required": ["question"],
        },
    },
    {
        "name": "make_image",
        "description": "GPT(이미지 담당)에게 이미지 제작을 맡깁니다. 저장된 PNG 파일 경로를 돌려받습니다.",
        "input_schema": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string", "description": "영어로 쓴 상세한 이미지 설명"},
                "size": {
                    "type": "string",
                    "enum": ["1024x1024", "1536x1024", "1024x1536"],
                    "description": "정사각형 / 가로 / 세로",
                },
            },
            "required": ["prompt"],
        },
    },
]

WORKER_NAMES = {"research": "제미나이 (조사)", "make_image": "GPT (이미지)"}


class Orchestrator:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    # ---- 팀원에게 일 하나 시키기 ----
    def _run_tool(self, name: str, args: dict) -> dict:
        if name == "research":
            return gemini_research(args["question"], self.settings)
        if name == "make_image":
            return gpt_image(args["prompt"], self.settings, args.get("size", "1024x1024"))
        raise ValueError(f"모르는 도구: {name}")

    def _safe_run_tool(self, name: str, args: dict) -> tuple[dict, bool]:
        """오류가 나도 프로그램이 멈추지 않고, 팀장에게 오류 내용을 알려줍니다."""
        try:
            return self._run_tool(name, args), False
        except Exception as e:  # noqa: BLE001
            return {"error": f"{type(e).__name__}: {e}"}, True

    # ---- 메인 루프 ----
    def run(self, task: str) -> Iterator[dict]:
        """이벤트 종류:
        leader   : 팀장이 한 말          {"type","text"}
        delegate : 팀원에게 일 맡김      {"type","worker","args"}
        result   : 팀원 결과            {"type","worker","result","is_error"}
        final    : 최종 보고서           {"type","text","report_path"}
        """
        messages = [{"role": "user", "content": task}]

        for _ in range(self.settings.max_steps):
            response = self.client.messages.create(
                model=self.settings.claude_model,
                max_tokens=8000,
                system=SYSTEM_PROMPT,
                tools=TOOLS,
                messages=messages,
            )
            messages.append({"role": "assistant", "content": response.content})

            texts = [b.text for b in response.content if b.type == "text" and b.text.strip()]
            tool_calls = [b for b in response.content if b.type == "tool_use"]

            if response.stop_reason != "tool_use" or not tool_calls:
                final = "\n\n".join(texts)
                yield {"type": "final", "text": final, "report_path": self._save_report(task, final)}
                return

            for t in texts:
                yield {"type": "leader", "text": t}
            for call in tool_calls:
                yield {"type": "delegate", "worker": WORKER_NAMES.get(call.name, call.name), "args": call.input}

            # 여러 일을 동시에(병렬로) 처리 → 조사와 이미지 제작을 함께 진행
            with ThreadPoolExecutor(max_workers=4) as pool:
                outcomes = list(pool.map(lambda c: self._safe_run_tool(c.name, c.input), tool_calls))

            tool_results = []
            for call, (result, is_error) in zip(tool_calls, outcomes):
                yield {"type": "result", "worker": WORKER_NAMES.get(call.name, call.name),
                       "result": result, "is_error": is_error}
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": call.id,
                    "content": json.dumps(result, ensure_ascii=False),
                    "is_error": is_error,
                })
            messages.append({"role": "user", "content": tool_results})

        # 최대 횟수를 넘기면, 지금까지 결과로 보고서를 쓰게 합니다.
        messages.append({"role": "user", "content": "작업 횟수 한도에 도달했습니다. 지금까지의 결과로 최종 보고서를 작성하세요."})
        response = self.client.messages.create(
            model=self.settings.claude_model, max_tokens=8000,
            system=SYSTEM_PROMPT, tools=TOOLS, tool_choice={"type": "none"}, messages=messages,
        )
        final = "\n\n".join(b.text for b in response.content if b.type == "text")
        yield {"type": "final", "text": final, "report_path": self._save_report(task, final)}

    def _save_report(self, task: str, text: str) -> str:
        os.makedirs(self.settings.output_dir, exist_ok=True)
        path = os.path.join(self.settings.output_dir, f"report_{int(time.time())}.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"# 요청\n\n{task}\n\n---\n\n{text}\n")
        return path
