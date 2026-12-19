"""설정: API 키와 모델 이름을 한 곳에서 관리합니다."""
import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()  # 같은 폴더의 .env 파일을 읽어옵니다.


@dataclass
class Settings:
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")

    # 팀장(클로드) / 조사원(제미나이) / 디자이너(GPT 이미지) 모델
    claude_model: str = os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-flash-latest")
    openai_image_model: str = os.getenv("OPENAI_IMAGE_MODEL", "gpt-image-2")

    output_dir: str = os.getenv("OUTPUT_DIR", "outputs")
    max_steps: int = int(os.getenv("MAX_STEPS", "8"))  # 팀장이 일을 시키는 최대 횟수

    def missing_keys(self) -> list[str]:
        names = {
            "ANTHROPIC_API_KEY": self.anthropic_api_key,
            "GEMINI_API_KEY": self.gemini_api_key,
            "OPENAI_API_KEY": self.openai_api_key,
        }
        return [k for k, v in names.items() if not v]
