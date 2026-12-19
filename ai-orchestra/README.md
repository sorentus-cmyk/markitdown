# 🎼 AI 오케스트라: 클로드 팀장 + 제미나이 조사 + GPT 이미지

AI 세 개가 한 팀이 되어 일합니다.

| 역할 | 담당 AI | 하는 일 |
|---|---|---|
| 👔 팀장 | Claude | 요청을 이해하고 계획을 세운 뒤 일을 나눠 줍니다. 결과를 검토하고 최종 보고서를 씁니다. |
| 🔎 조사 담당 | Gemini | 구글 검색으로 최신 정보를 찾고, 출처를 함께 가져옵니다. |
| 🎨 이미지 담당 | GPT | 팀장이 쓴 설명대로 이미지를 그립니다. |

## 동작 원리 (한 장 요약)

```
사용자 요청
   ↓
👔 클로드 (팀장): "조사가 필요하네 → 제미나이, 썸네일도 필요하네 → GPT"
   ├─→ 🔎 제미나이: 웹 검색 + 정리 ─┐
   └─→ 🎨 GPT: 이미지 생성 ─────────┤  (두 일은 동시에 진행)
   ↓ ←──────────── 결과 보고 ───────┘
👔 클로드: 결과 검토 → 부족하면 다시 지시 → 최종 보고서 작성
```

핵심은 **"도구 사용(tool use)"** 기능입니다. 클로드에게 `research`(조사), `make_image`(이미지)라는
두 개의 도구를 알려주면, 클로드가 필요할 때 스스로 "이 도구를 이런 내용으로 써줘"라고 요청합니다.
우리 코드는 그 요청을 받아 실제로 제미나이나 GPT를 호출하고, 결과를 다시 클로드에게 돌려줍니다.

## 파일 구성

| 파일 | 설명 |
|---|---|
| `leader.py` | 팀장(클로드). 일을 나누고, 결과를 모으는 핵심 반복문 |
| `workers.py` | 팀원(제미나이 조사, GPT 이미지) 호출 코드 |
| `config.py` | API 키, 모델 이름 설정 |
| `app.py` | 🖥️ 웹 앱 화면 (Streamlit) |
| `cli.py` | ⌨️ 터미널에서 쓰는 버전 |

## 시작하기 (차근차근)

### 1단계: API 키 3개 준비
- Claude: https://console.anthropic.com → API Keys
- Gemini: https://aistudio.google.com → Get API key
- OpenAI: https://platform.openai.com → API keys
  (이미지 모델은 OpenAI 계정에서 조직 인증(Verification)이 필요할 수 있습니다.)

> ⚠️ API는 사용한 만큼 요금이 나옵니다. 특히 이미지 생성과 검색은 건당 비용이 있으니
> 각 사이트에서 사용 한도(limit)를 먼저 설정해 두세요.

### 2단계: 파이썬 설치 확인
터미널(맥: 터미널, 윈도우: PowerShell)에서:
```bash
python --version     # 3.10 이상이면 OK
```

### 3단계: 이 폴더로 이동해서 패키지 설치
```bash
cd ai-orchestra
python -m venv .venv                 # 이 프로젝트 전용 공간 만들기
source .venv/bin/activate            # 윈도우는: .venv\Scripts\activate
pip install -r requirements.txt
```

### 4단계: 키 넣기
`.env.example` 파일을 복사해서 이름을 `.env` 로 바꾸고, 안에 키 3개를 붙여 넣습니다.
(앱에서는 왼쪽 사이드바에 직접 입력해도 됩니다.)

### 5단계: 실행!
**앱으로 실행 (추천)**
```bash
streamlit run app.py
```
브라우저가 열리면 할 일을 적고 🚀 시작을 누르세요. 결과 이미지와 보고서는 `outputs/` 폴더에 저장됩니다.

**터미널로 실행**
```bash
python cli.py "2026년 전기차 시장 동향을 조사하고 블로그 썸네일도 만들어줘"
```

## 모델 바꾸기
모델 이름은 자주 바뀝니다. 오류가 "model not found" 류라면, 각 회사 문서에서 현재 이름을 확인해
`.env` 또는 앱의 "모델 이름 (고급)" 칸에서 바꾸세요.

| 설정 | 기본값 |
|---|---|
| `CLAUDE_MODEL` | `claude-sonnet-5-5` (더 똑똑한 팀장을 원하면 `claude-opus-5-5`, 비용은 더 큼) |
| `GEMINI_MODEL` | `gemini-flash-latest` (최신 Flash를 가리키는 별칭) |
| `OPENAI_IMAGE_MODEL` | `gpt-image-2` |

## 확장 아이디어
- 팀원 추가: `workers.py`에 함수를 만들고, `leader.py`의 `TOOLS` 목록과 `_run_tool`에 한 줄씩 추가하면 끝입니다.
  (예: 번역 담당, 코드 담당, 엑셀 정리 담당)
- 팀장 성격 바꾸기: `leader.py`의 `SYSTEM_PROMPT`를 고치면 됩니다.
