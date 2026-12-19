"""터미널에서 실행하는 버전.

사용법:  python cli.py "전기차 시장 최신 동향을 조사하고 블로그 썸네일도 만들어줘"
"""
import sys

from config import Settings
from leader import Orchestrator


def main():
    task = " ".join(sys.argv[1:]) or input("팀장에게 맡길 일을 입력하세요: ")
    settings = Settings()
    if missing := settings.missing_keys():
        sys.exit(f".env 파일에 키가 없습니다: {', '.join(missing)}")

    for ev in Orchestrator(settings).run(task):
        if ev["type"] == "leader":
            print(f"\n👔 팀장(클로드): {ev['text']}")
        elif ev["type"] == "delegate":
            print(f"\n➡️  {ev['worker']} 에게 지시: {ev['args']}")
        elif ev["type"] == "result":
            mark = "❌ 실패" if ev["is_error"] else "✅ 완료"
            r = ev["result"]
            summary = r.get("error") or r.get("path") or (r.get("answer", "")[:200] + "…")
            print(f"   {mark} {ev['worker']}: {summary}")
        elif ev["type"] == "final":
            print("\n" + "=" * 60 + "\n📋 최종 보고서\n" + "=" * 60)
            print(ev["text"])
            print(f"\n(저장됨: {ev['report_path']})")


if __name__ == "__main__":
    main()
