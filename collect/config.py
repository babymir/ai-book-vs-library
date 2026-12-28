"""수집 설정. 바꿀 값은 모두 여기에 둔다."""
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent
CACHE_DIR = APP_DIR / "cache"  # 받은 원본 응답(저장소에 올리지 않음)
OUT_FILE = APP_DIR / "site" / "data" / "data.json"
INDEX_FILE = OUT_FILE.parent / "books.json"  # 붙여 넣은 이름을 찾는 표
NEXT_FILE = OUT_FILE.parent / "next.json"  # 다 읽은 책 → 다음 책

# API 키: 환경변수 → 없으면 홈 폴더 설정 파일. 저장소·화면에는 절대 넣지 않는다.
GENRANK_KEY_ENV = "GENRANK_API_KEY"
GENRANK_KEY_FILE = Path.home() / ".config/genrank/api_key"
LIBRARY_KEY_ENV = "DATA4LIBRARY_API_KEY"
LIBRARY_KEY_FILE = Path.home() / ".config/data4library/api_key"

GENRANK_PAGE = "https://www.genrank.com"
GENRANK_BOOKS_PAGE = f"{GENRANK_PAGE}/ko-kr/c/content-books-children"  # 네 질문이 속한 분야
GENRANK_QUESTION_PAGE = GENRANK_PAGE + "/ko-kr/q/{slug}"  # 질문 하나의 페이지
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
LOW_LOANS = 10          # 화면의 마지막(LOAN_SHOW번째) 책 대출이 이 건수 이하면 한두 건에 순위가 바뀐다 → '기록 적음' 안내
PICKS = 5               # 화면 맨 앞의 AI 추천에 빠진 책 수
NEXT_SHOW = 3           # 다 읽은 책마다 보여 줄 다음 책 수
NEXT_CALLS = 40         # 다음 책을 찾으려고 한 번 실행에 나이마다 새로 부르는 도서별 이용 분석 수
AI_WEEKS = 4            # 'AI가 말하지 않음'을 따지는 측정 주 수(GenRank cells_4w와 같은 기간)

# 권 번호: 같은 책의 다른 권이 VOLUME_GAP 안에 있어야 권 번호로 본다. 그 밖의 숫자는 출판사 총서 번호일 수 있다.
MAX_VOLUME = 99
VOLUME_GAP = 3
VOLUME_SEARCH_MAX = 10  # 이 번호 이하인데 다른 권이 안 보이면 도서 검색으로 한 번 더 찾는다

# 어린이 책이 아닌 것: ISBN 부가기호 첫 자리 0=어른, 4=청소년. 학습 문제집은 낱말로 거른다.
NOT_CHILDREN_SYMBOLS = ("0", "4")
BOOK_ISBN_PREFIXES = ("978", "979")
NOT_CHILDREN_WORDS = ["고등학", "고등 ", "중등", "수능", "문제집", "쎈", "EBS", "모의고사", "자격증"]
AUTHOR_ROLE_WORDS = {"지은이", "글쓴이", "그린이", "옮긴이", "그림", "지음", "옮김", "원작", "동화", "엮음", "감수",
                     "만화", "정보글", "글그림", "시리즈", "번역", "집필", "and", "the", "pictures",
                     "저자", "편집부", "편집", "기획", "해설", "기획저자", "글쓴이", "옮김이", "시나리오", "illustrated", "illustrations"}

# 한 줄로 묶을 시리즈: (이름, 다듬은 제목에 들어 있는 말, 지은이). 여기 없는 책은 제목이 같은 권끼리만 묶인다.
SERIES = [
    ("흔한남매", "흔한남매", ""),
    ("100층짜리 집", "100층짜리집", ""),
    ("장갑 친구들", "장갑$", "유설화"),
    ("건전지", "^건전지", "강인숙"),
    ("꽁꽁꽁", "^꽁꽁꽁", "윤정주"),
    ("오싹오싹", "^오싹오싹(크레용|팬티|당근|친구들)", "레이놀즈"),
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

# 목록에서는 따로 보이지만, AI가 하나를 말했으면 나머지도 '답에 없음'으로 세지 않는 자매 책: (이름, 다듬은 제목, 지은이)
SISTERS = [
    ("어벤저스", "어벤저스$", "고희정"),
    ("설민석 대모험", "^설민석의.*대모험$", ""),
    ("구름빵", "^구름빵", ""),
    ("두더지(김상근)", "^두더지의", "김상근"),
    ("달토끼 발레단", "^달토끼.*발레단$", "안수민"),
]

# 같은 소리를 다르게 적은 글자: '어벤져스'와 '어벤저스'를 같은 이름으로 본다
SAME_SOUND = str.maketrans("져죠쥬쟈쳐쵸츄챠", "저조주자처초추차")
SIMILAR_NAME = 0.8  # check.py: 'AI 답에 없음'인 책과 이만큼 닮은 이름이 AI 답에 있으면 사람에게 알린다
