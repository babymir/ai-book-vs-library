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
LIBRARY_BASE = "https://data4library.kr/api"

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
LOAN_FETCH = 200        # 지역마다 받아 올 인기대출 권 수(= "많이 빌린 200권")
LOAN_SHOW = 30          # 화면에 보여 줄 줄 수(시리즈는 한 줄)
LOW_LOANS_AT_50 = 3     # 50번째 책의 대출이 이 건수 이하면 순위가 거의 동점 → '기록 적음' 안내

# 어린이 책이 아닌 것: ISBN 부가기호 첫 자리 0=어른, 4=청소년. 학습 문제집은 낱말로 거른다.
NOT_CHILDREN_SYMBOLS = ("0", "4")
NOT_CHILDREN_WORDS = ["고등학", "고등 ", "중등", "수능", "문제집", "쎈", "EBS", "모의고사", "자격증"]
AUTHOR_ROLE_WORDS = {"지은이", "글쓴이", "그린이", "옮긴이", "그림", "지음", "옮김", "원작", "동화", "엮음", "감수",
                     "만화", "정보글", "글그림", "시리즈", "번역", "집필", "and", "the", "pictures"}

# 한 줄로 묶을 시리즈: (이름, 다듬은 제목에 들어 있는 말, 지은이). 여기 없는 책은 제목이 같은 권끼리만 묶인다.
SERIES = [
    ("흔한남매", "흔한남매", ""),
    ("100층짜리 집", "100층짜리집", ""),
    ("장갑 친구들", "장갑$", "유설화"),
    ("건전지", "^건전지", "강인숙"),
    ("꽁꽁꽁", "^꽁꽁꽁", "윤정주"),
    ("오싹오싹", "^오싹오싹(크레용|팬티|당근|친구들)", "에런"),
    ("빵도둑", "^빵도둑", "시바타"),
    ("캐치! 티니핑", "티니핑", ""),
    ("뽀로로", "뽀로로", ""),
    ("엉덩이 탐정", "엉덩이탐정", ""),
    ("까만 크레파스", "^까만크레파스", ""),
    ("편의점(김영진)", "편의점$", "김영진"),
    ("에그박사", "^에그박사", ""),
    ("빨간내복야코", "빨간내복야코", ""),
    ("슈뻘맨", "슈뻘맨", ""),
    ("놓지 마", "^놓지마", "신태훈"),
    ("이상한 무인 가게", "^이상한무인", ""),
    ("파뿌리24", "^파뿌리", ""),
    ("고구마구마", "^고구마(구마|랑깨|유)", "사이다"),
    ("토끼 베이커리", "토끼베이커리$", ""),
    ("백앤아", "백앤아", ""),
    ("소맥거핀", "소맥거핀", ""),
    ("웃소", "^웃소", ""),
    ("Oxford Reading Tree", "^oxfordreadingtree", ""),
]
