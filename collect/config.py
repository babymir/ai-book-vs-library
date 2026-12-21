"""수집 설정. 바꿀 값은 모두 여기에 둔다."""
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent
CACHE_DIR = APP_DIR / "cache"  # 받은 원본 응답(저장소에 올리지 않음)
OUT_FILE = APP_DIR / "site" / "data" / "data.json"

# API 키: 환경변수 → 없으면 홈 폴더 설정 파일. 저장소·화면에는 절대 넣지 않는다.
GENRANK_KEY_ENV = "GENRANK_API_KEY"
GENRANK_KEY_FILE = Path.home() / ".config/genrank/api_key"
LIBRARY_KEY_ENV = "DATA4LIBRARY_API_KEY"
LIBRARY_KEY_FILE = Path.home() / ".config/data4library/api_key"

GENRANK_BASE = "https://www.genrank.com/api/v2"
GENRANK_PAGE = "https://www.genrank.com"
LIBRARY_BASE = "http://data4library.kr/api"

# 나이 갈래: 정보나루 age 코드 + 그 나이에 맞는 GenRank 질문
AGE_GROUPS = [
    {
        "id": "baby",
        "label": "영유아 (0~5세)",
        "library_age": "0",
        "questions": ["books-children-best-general", "books-children-best-general-3"],
    },
    {
        "id": "school",
        "label": "초등학생 (8~13세)",
        "library_age": "8",
        "questions": ["books-children-best-general-2", "books-children-best-general-4"],
    },
]

# 정보나루 시도 코드
REGIONS = {
    "": "전국", "11": "서울", "21": "부산", "22": "대구", "23": "인천", "24": "광주",
    "25": "대전", "26": "울산", "29": "세종", "31": "경기", "32": "강원", "33": "충북",
    "34": "충남", "35": "전북", "36": "전남", "37": "경북", "38": "경남", "39": "제주",
}

LOAN_DAYS = 30          # 인기대출 기간(일)
LOAN_FETCH = 200        # 지역마다 받아 올 인기대출 권 수
LOAN_SHOW = 30          # 화면에 보여 줄 묶음 수
TOP_N = 50              # "또래 대출 상위 N위 안" 기준
SMALL_SAMPLE = 10       # 1위 대출 건수가 이보다 적으면 '표본 적음' 표시

# 아동 책이 아닌데 빌린 사람 나이 때문에 섞이는 책(학습 문제집 등)
NOT_CHILDREN_WORDS = ["고등", "중등", "수능", "문제집", "쎈", "EBS", "모의고사", "자격증"]
