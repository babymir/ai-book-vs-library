# AI가 권한 책, 우리 아이들이 빌린 책

AI는 아이 책을 추천하면서 **찾을 수 없는 책**을 권하기도 하고, 아이들이 **많이 빌리는 책**을 빠뜨리기도 합니다. 도서관에 가기 전에 둘 다 확인하는 웹 화면입니다.

1. **찾지 못한 책 서가**: AI가 지은이까지 말했지만 도서관 정보나루·국립중앙도서관·예스24에서 찾지 못한 책 16권이 속이 빈 책등으로 꽂혀 있습니다. 누르면 AI가 한 말과, 대신 빌릴 그 작가의 진짜 책이 나옵니다.
2. **AI가 빠뜨린 책**: 우리 지역 또래가 지난 30일 동안 많이 빌렸는데 최근 4주 AI 답에 없던 책을 보여 줍니다.
3. **내가 받은 답 확인**: ChatGPT나 Gemini의 답을 붙여 넣으면 또래도 빌리는 책인지, 이름이 맞는지 한 권씩 알려 줍니다.
4. 고른 책을 대출 카드에 적어 도서관에 갑니다.

- 화면: https://babymir.github.io/ai-book-vs-library/
- 출처: [GenRank.com](https://www.genrank.com) (AI 답변 측정) · [도서관 정보나루](https://www.data4library.kr) (공공도서관 대출 기록)

![휴대폰 화면 세 장. 빈 책등을 누르면 AI가 권했지만 찾지 못한 책의 이야기와 대신 빌릴 책이 나오고, 담은 책은 화면 아래 대출 카드에 적힌다. 견줘 본 결과는 첫 번째만 펼쳐 두었다](docs/phone.jpg)

![컴퓨터 화면. 왼쪽에 찾지 못한 책 서가, 오른쪽에 대출 카드](docs/desktop.jpg)

(사진에서는 책 표지를 가렸습니다. 실제 화면에는 표지가 나옵니다.)

## 만든 이유

방학 동안 아이에게 권해 줄 책을 찾다가 만들었습니다. AI에게 물어 받은 목록과 도서관에서 아이들이 실제로 빌리는 책이 얼마나 같은지 궁금했습니다.

## 누가, 언제 쓰나

| | |
|---|---|
| 쓰는 사람 | 방학에 아이(0~5세, 초등) 책을 고르는 부모 |
| 여는 순간 | AI에게 추천 목록을 받은 직후, 도서관에 가기 전 |
| 지금은 | 추천 목록을 한 권씩 검색해야 하고, 우리 동네 또래가 실제로 읽는 책인지는 알기 어려움 |
| 여기서는 | 찾지 못한 책은 거르고, 받은 답을 붙여 넣어 한 번에 확인하고, 또래가 많이 빌렸는데 AI 답에 없던 책부터 보고, 빌릴 책을 대출 카드에 적어 도서관에 감 |

## 견줘 보니 드러난 것 (2026년 12월 20일 측정 주)

- 『다판다 편의점』은 자료가 있는 15개 시도 중 **13곳**에서 초등학생 대출 상위 30종(시리즈는 한 종으로 셈)에 들었지만, 초등 책을 물은 AI 답 **51개**에는 한 번도 없었습니다.
- AI가 지은이까지 말하며 권한 책 가운데 16권은 세 곳에서 찾지 못했습니다. Gemini는 윤강미 작가의 『나무 에어컨』을 권하며 “거대한 나무 한 그루가 온 동네 주민들에게 시원한 그늘과 에어컨 같은 바람을 선사하는 이야기”라고 줄거리까지 말했습니다. 16권 중 15권은 Gemini, 1권은 구글 AI 개요의 답입니다.
- AI가 책 이름을 틀리게 부른 경우 4종을 사람이 확인했습니다. Claude는 『백호 소녀 은가비』를 4주 내내 ‘백호소녀 응갑이’라고 불렀습니다.
- 네 주를 모두 잰 AI 6곳이 초등학생에게 권한 책 이름 185개 중 112개(61%)는 한 주만 나오고 사라졌습니다.

세는 코드는 `collect/facts.py`이고, 화면에는 근거와 출처를 함께 적습니다. 자료를 새로 받으면 숫자도 바뀝니다.

## 화면

| 화면 | 주소 예 | 내용 |
|---|---|---|
| 첫 화면 | [`/`](https://babymir.github.io/ai-book-vs-library/) | 전국 초등학생. 찾지 못한 책 서가와 AI 추천에 빠진 인기 책 5권 |
| 찾지 못한 책 | [`/not-found/`](https://babymir.github.io/ai-book-vs-library/not-found/) | 16권 모두와 확인한 방법 |
| 지역·나이별 | [`/seoul/school/`](https://babymir.github.io/ai-book-vs-library/seoul/school/), [`/jeju/baby/`](https://babymir.github.io/ai-book-vs-library/jeju/baby/) | 전국과 17개 시도 × 두 나이 |
| 질문별 | [`/question/must-read/`](https://babymir.github.io/ai-book-vs-library/question/must-read/) | AI에게 물은 질문 4개. AI가 말한 책을 전국 또래가 많이 빌린 순서로 |
| 책별 | `/book/책이름-지은이/` | AI가 말했는지, 지역별 대출 순위와 건수 |

- **AI 답 붙여 넣기**: 답에서 책 이름을 찾아 고른 지역·나이의 인기대출 200권과 잇습니다. ‘이상한 어머니’처럼 AI가 틀리게 부른 이름은 『이상한 엄마』로 고쳐 주고, 찾지 못한 책은 찾지 못했다고 적습니다. 글은 브라우저 안에서만 다루고 어디에도 보내지 않습니다. 이번 주 AI가 실제로 한 답으로 바로 해 볼 수 있습니다.
- 결과는 HTML에 미리 적혀 있어 자바스크립트가 꺼져 있어도 책 목록이 보입니다. 화면마다 제목·설명이 따로 있고 `sitemap.xml`에 모두 들어 있습니다.
- **대출 카드**: ‘담기’를 누른 책의 이름·권 번호·지은이·분류 번호를 적고, 읽은 책에는 날짜 도장을 찍습니다. 가족에게 글로 보내거나, 그림 한 장으로 저장하거나(`site/card_image.js`), 카드만 종이에 인쇄할 수 있습니다. 이 브라우저에만 저장합니다.
- **GenRank 질문으로 가는 링크**: 책마다 옆에 붙어 있습니다. AI가 말한 책은 그 책이 나온 질문으로, AI 답에 없던 책은 그 나이에 물은 질문 두 개로 갑니다.
- **공유 그림**: 지역·나이·질문 화면마다 그 화면의 숫자와 책이 적힌 그림이 메신저에 보입니다(`collect/share_images.py`).
- **다시 왔을 때**: 지난번에 보던 지역으로 바로 가고, 자료가 바뀌었으면 새로 올라온 책을 알려 줍니다. ‘이번 주 AI 답에 새로 나온 책’은 매주 바뀝니다.
- **휴대폰**: 폭 900px 아래에서는 책 5권이 표지·제목·담기 단추가 있는 한 줄씩으로 바뀌고, 대출 카드는 화면 아래에 붙은 띠가 됩니다. 담으면 책 이름이 띠에 바로 적히고 누르면 펼쳐집니다. 자바스크립트가 꺼져 있으면 본문 끝의 보통 카드로 남습니다. 320px부터 1440px까지 옆으로 넘치지 않는 것을 확인했습니다.
- **안 될 때**(`site/app.js`의 `go`, `collect/pages.py`의 `warn`):
  - 3초 넘게 늦으면 "응답이 늦어지고 있습니다", 15초가 넘거나 실패하거나 빈 결과가 오면 "불러오지 못했습니다"와 다시 불러오기. 보던 화면과 대출 카드는 그대로 둡니다.
  - 정보나루가 자료를 주지 않은 지역은 알리고 전국 기록을 보여 줍니다. 기록이 적은 지역도 알립니다.
  - 표지를 못 불러오면 책 이름을 적은 칸을 보여 줍니다. 자료가 열흘 넘게 오래되면 알립니다.

## 화면마다 다른 주소·제목·공유 그림

만든 화면은 `gh-pages` 브랜치에 있고 모두 [sitemap.xml](https://babymir.github.io/ai-book-vs-library/sitemap.xml)에 들어 있습니다. 제목·설명·공유 그림은 `collect/frame.py`의 `Page.html`이 화면마다 따로 답니다.

| 주소 | title | og:image |
|---|---|---|
| [`/not-found/`](https://babymir.github.io/ai-book-vs-library/not-found/) | AI가 권했지만 찾지 못한 어린이책 16권 | [`share/not-found.png`](https://babymir.github.io/ai-book-vs-library/share/not-found.png) |
| [`/seoul/school/`](https://babymir.github.io/ai-book-vs-library/seoul/school/) | AI 추천에 빠진 서울 초등학생 인기 책 | [`share/seoul-school.png`](https://babymir.github.io/ai-book-vs-library/share/seoul-school.png) |
| [`/busan/baby/`](https://babymir.github.io/ai-book-vs-library/busan/baby/) | AI 추천에 빠진 부산 0~5세 아이 인기 책 | [`share/busan-baby.png`](https://babymir.github.io/ai-book-vs-library/share/busan-baby.png) |
| [`/question/must-read/`](https://babymir.github.io/ai-book-vs-library/question/must-read/) | “초등학생 필독서 추천해 줘” AI가 말한 책, 또래는 빌렸을까 | [`share/question-must-read.png`](https://babymir.github.io/ai-book-vs-library/share/question-must-read.png) |
| [`/question/learning-comic/`](https://babymir.github.io/ai-book-vs-library/question/learning-comic/) | “아이들이 좋아하는 학습만화 추천해 줘” AI가 말한 책, 또래는 빌렸을까 | [`share/question-learning-comic.png`](https://babymir.github.io/ai-book-vs-library/share/question-learning-comic.png) |
| [`/question/picture-book/`](https://babymir.github.io/ai-book-vs-library/question/picture-book/) | “3~5세 아이 그림책 추천해 줘” AI가 말한 책, 또래는 빌렸을까 | [`share/question-picture-book.png`](https://babymir.github.io/ai-book-vs-library/share/question-picture-book.png) |
| [`/question/korean-picture-book/`](https://babymir.github.io/ai-book-vs-library/question/korean-picture-book/) | “한국 작가 창작 그림책 추천해 줘” AI가 말한 책, 또래는 빌렸을까 | [`share/question-korean-picture-book.png`](https://babymir.github.io/ai-book-vs-library/share/question-korean-picture-book.png) |

책 화면도 책마다 제목과 설명이 다르고, 공유 그림은 공통 그림(`share.png`)을 씁니다.

## GenRank.com으로 가는 링크가 붙은 곳

| 화면의 데이터 | 옆에 붙은 링크 |
|---|---|
| 찾지 못한 책 16권 | 책마다 AI가 그 책을 말한 질문 |
| AI 추천에 빠진 책 5권 | 책마다 그 나이에 물은 질문 두 개 |
| 이번 주 AI 답에 새로 나온 책, AI가 권한 책 목록 | 그 책이 나온 질문 |
| 또래가 많이 빌린 책 목록 | AI가 말한 책은 그 책이 나온 질문, 아니면 질문 두 개 |
| 질문별 화면 | 그 질문 |
| 책별 화면 | 그 나이에 물은 질문 두 개와 어린이책 분야 |

연결한 페이지: [그림책](https://www.genrank.com/ko-kr/q/books-children-best-general), [한국 창작 그림책](https://www.genrank.com/ko-kr/q/books-children-best-general-3), [필독서](https://www.genrank.com/ko-kr/q/books-children-best-general-2), [학습만화](https://www.genrank.com/ko-kr/q/books-children-best-general-4) 질문과 [어린이책 분야](https://www.genrank.com/ko-kr/c/content-books-children). 링크를 만드는 곳은 `collect/frame.py`의 `Page.asked`입니다.

## 화면을 이렇게 정한 이유

- **순서**: 거를 책(찾지 못한 책 서가), 빌릴 책 5권, 내가 받은 답 확인, 견줘 본 결과 순서입니다. 근거가 되는 긴 목록은 접어서 맨 뒤에 둡니다.
- **빈 책등**: 찾지 못한 책은 표지가 없으니 점선 테두리만 있는 책등으로 그렸습니다. 휴대폰에서는 일곱째 책등이 반쯤 걸려 옆으로 더 있다는 것을 알립니다.
- **색**: 도서관에서 보던 물건에서 가져왔습니다. 짙은 초록(`#24513c`)은 책등, 누런색(`#f5e6bf`)은 대출 카드, 빨강(`#a8321f`)은 날짜 도장, 바탕(`#faf8f3`)은 종이입니다. 그라데이션과 이모지는 쓰지 않습니다. 빨강은 도장과 'AI 답에 없음', AI가 틀리게 부른 이름, 찾지 못한 책처럼 눈에 띄어야 하는 곳에만 씁니다.
- **글꼴**: Pretendard 하나만 쓰고 크기와 굵기로 구분합니다. 휴대폰 본문은 16px, 덧붙이는 글은 14px이며 이보다 작은 글자는 없습니다.
- **여백과 순서(휴대폰)**: 좌우 여백 20px, 구역 사이 28px입니다. 표지 104px 옆에 제목·지은이·대출 순위·담기를 세로로 놓아 한 손으로 고를 수 있게 했습니다. 정한 값은 `site/style.css`의 `@media (max-width: 900px)`에 있습니다.
- **누르는 곳**: 담기·지우기·도장 단추는 휴대폰에서 높이가 44px 이상입니다.
- **실제로 잰 값**(2026-12-23, `python3 collect/measure.py`로 다시 잴 수 있음):

| 화면 4개를 폭 320·360·390·768·1280px에서 | 잰 값 |
|---|---|
| 옆으로 넘침 | 모두 0px |
| 가장 낮은 글자 명암비 | 6.3:1 |
| 가장 작은 글자 | 14px |
| 높이 44px, 폭 40px보다 작은 단추·입력칸·책등 | 없음 |

- **분류 번호**: 책등의 청구기호 라벨처럼 표지 위에 붙였습니다. 서가에서 책을 찾을 때 쓰는 번호입니다.

## GenRank.com API를 부르는 곳

[`collect/genrank_api.py`](collect/genrank_api.py)가 `https://www.genrank.com/api/v2`에 요청하고, [`collect/build.py`](collect/build.py)가 받은 답을 대출 기록과 엮습니다. 배포한 화면은 이렇게 받아 만든 결과라 브라우저에서는 API를 부르지 않습니다(키를 드러내지 않고 호출을 아끼려고).

- `/runs`: 최신 완료 측정 주
- `/questions/{slug}/results`: AI 6곳의 답 원문(response_text)과 답에 나온 책 이름(entities), 지난 4주 답(주마다 받아 이름이 나온 주를 셈)
- 질문 4개: 3~5세 그림책 / 한국 작가 창작 그림책(영유아), 초등학생 필독서 / 학습만화(초등)
- 이번 주와 앞선 3주, 모두 4주치 답을 받아 '답에 없음'을 가립니다. 11월 29일 주에는 빙 코파일럿과 구글 AI 모드의 답도 들어 있어 함께 셌습니다.
- 처음에는 GenRank 호출 17건(질문 4개 × 4주 + `/runs`), 그다음 주부터는 5건

## 엮는 외부 데이터

- 도서관 정보나루 Open API: 인기대출도서(`loanItemSrch`, 나이·시도·기간), 도서 검색(`srchBooks`)
- 정보나루 사무국 [공개 답변](https://www.data4library.kr/question/4604)(2026-11-04)에 따라 출처를 표기해 사용합니다.
- **표지 조건**: 같은 답변에서 영리 서비스에는 표지 이미지 주소를 쓸 수 없다고 했습니다. 이 화면은 광고·판매가 없는 개인 작품이라 표지를 보여 주며, 저장·재배포하지 않습니다. 영리 서비스에 옮겨 쓰려면 표지를 빼야 합니다(`collect/frame.py`의 `cover`가 표지 대신 책 이름을 적은 칸을 그립니다).

## 책을 잇는 방법

AI 답에는 책 번호(ISBN)가 없어 이름으로 맞춰야 합니다. 이름만 보면 그림책 『기억의 집』이 같은 이름의 어른 책에 붙는 일이 생겨 이렇게 합니다.

1. 이름이 같은 책을 찾고, AI 답에서 책 이름 둘레의 글에 지은이가 있는지 대조합니다(`collect/match.py`).
2. 결과를 `cache/확인표.tsv`로 남겨 사람이 보고, 틀린 것은 `collect/fixes.json`에 적습니다. 어느 책인지 알 수 없으면 잇지 않습니다.
3. 대출 순위와 건수는 정보나루 원본 값을 그대로 씁니다. 시리즈는 가장 많이 빌린 권 한 줄만 보이고 건수를 더하지 않습니다.
4. 어린이 책은 ISBN 부가기호로 가립니다. 기호가 빈 책은 같은 지은이나 출판사의 다른 책이 모두 어린이 책일 때, 또는 사람이 확인했을 때(`collect/children_checked.json`)만 넣습니다.
5. 권 번호는 같은 책의 다른 권이 함께 확인될 때만 적습니다(`collect/volumes.py`). 정보나루의 번호 칸에는 『긴긴밤』 83처럼 출판사 총서 번호도 섞여 있습니다.
6. 'AI 답에 없음'은 책 이름을 4주치 답 원문에서도 찾아보고 정합니다. '어벤져스/어벤저스'처럼 소리가 같은 표기는 같게 보고, 시리즈와 자매 책(`config.py`의 SISTERS)이 나왔으면 '없음'으로 세지 않습니다. 이름은 있는데 같은 책인지 모르면 '확인하지 못함'으로 적고 추천에서 뺍니다.
7. `collect/check.py`가 화면 자료를 원본 응답과 한 줄씩 대조하고, 만든 HTML의 순위·책 이름·건수가 자료와 같은지 보고, 비슷한 이름이 AI 답에 있으면 사람이 보도록 알립니다.

## '찾지 못한 책'을 확인한 방법

1. GenRank의 4주치 답에서 도서관 책과 이어지지 않은 이름을 모두 모아 정보나루 도서 검색으로 찾았습니다. 그래도 없는 이름 107개에는 사람·출판사 이름과 세트 상품이 섞여 있어 책으로 권한 것만 골랐습니다.
2. 국립중앙도서관과 예스24에서 다시 찾았습니다. 이 단계에서 『점과 선과 새』, 『아주 커다란 언덕』 같은 실제 신간이 걸러졌습니다.
3. AI가 지은이까지 말했고 세 곳 모두에 같은 이름의 책이 없는 16권만 [`collect/not_found.json`](collect/not_found.json)에 적었습니다. 지은이가 없거나 외국 책을 옮긴 이름일 수 있는 것은 뺐습니다.
4. 검색이 진짜 책을 놓치지 않는지 보려고 실제 책 15권을 같은 방법으로 국립중앙도서관에서 찾았고, 15권이 모두 나왔습니다.
5. `collect/check.py`가 AI의 말이 답 원문과 글자 그대로 같은지, 정보나루에 정말 없는지 매번 다시 봅니다.

## 붙여 넣은 글에서 책 이름을 찾는 방법

[`site/paste_match.js`](site/paste_match.js)가 『』《》 같은 책 이름 표시를 먼저 보고, 없으면 목록 줄의 앞부분을 봅니다. 찾은 이름은 `collect/paste_index.py`가 만든 책 1,995종(전국·시도별로 많이 빌린 200권과 AI가 이번 주 말한 책)과 잇습니다.

저장해 둔 실제 AI 답 103개를 그대로 넣어 본 결과입니다(`collect/paste_test.js`, 2026-12-23).

- 도서관 자료에 있는 책 607개 중 **555개(91%)**를 찾았습니다.
- GenRank가 뽑은 이름 전체로는 906개 중 744개(82%)입니다. 이 906개에는 서점·출판사처럼 책이 아닌 이름도 조금 섞여 있습니다.
- 긴 문장 속에 따옴표 없이 적힌 책은 놓칠 수 있습니다.

## 직접 돌리기

파이썬 3.10 이상이면 되고 따로 설치할 것은 없습니다(공유 그림을 만들거나 화면을 잴 때만 playwright가 필요합니다). 저장소를 받은 폴더에서:

```bash
export GENRANK_API_KEY=...          # 저장소에 넣지 않음
export DATA4LIBRARY_API_KEY=...
python3 collect/build.py            # 최신 완료 주로 자료와 화면 생성
python3 collect/pages.py            # 화면만 다시 만들 때
python3 collect/share_images.py     # (선택) 화면별 공유 그림. playwright 필요, 없으면 공통 그림을 씀
python3 collect/check.py            # 원본과 대조
python3 collect/paste_test_data.py && node collect/paste_test.js  # 붙여 넣기 시험(node 필요)
python3 collect/measure.py          # (선택) 화면 실측. playwright 필요
python3 -m http.server -d site 8765 # http://localhost:8765
```

- API 응답은 `cache/`(저장소 제외)에 저장해 같은 요청을 다시 부르지 않습니다.
- 화면은 만들어 둔 HTML만 보여 주고 API를 부르지 않아 키가 드러나지 않습니다.
- `site/`에는 화면을 움직이는 파일만 저장소에 넣습니다. 만들어진 HTML과 `data.json`은 `gh-pages` 브랜치에 있습니다.
- 배포: `bash deploy.sh` (만든 화면을 `gh-pages` 브랜치로 올림)

## 한계

- 나이는 책을 빌린 회원증의 나이입니다. 부모 회원증으로 빌린 책은 들어 있지 않습니다.
- 많이 빌린 책이 좋은 책이라는 뜻은 아닙니다. AI 추천도 책의 품질·판매 순위가 아닙니다.
- 붙여 넣기에서 '200권 밖'은 그 지역 또래의 인기대출 200권에 없다는 뜻일 뿐, 도서관에 없거나 나쁜 책이라는 뜻이 아닙니다. 틀린 이름은 사람이 확인한 것만 '틀렸다'고 적고, 나머지는 비슷한 이름으로만 알립니다.
- '찾지 못한 책'은 2026년 12월 23일에 세 곳에서 찾지 못했다는 뜻입니다. 막 나왔거나 등록되지 않은 책일 수 있어 '없는 책'이라고 단정하지 않습니다.
- 'AI 답에 없음'은 위 질문에 대한 최근 4주의 답이 기준입니다. 다르게 물으면 나올 수도 있습니다. 권 번호만 다르면 말한 것으로 셉니다.
- AI 답에 지은이가 없던 책은 이름만으로 이었습니다.
- 대출 기록이 적은 지역은 순위가 쉽게 바뀌어 화면에 알립니다. 정보나루가 자료를 주지 않은 지역(이번 주 강원·전북)은 전국 기록을 보여 줍니다.

## AI 도구 사용

- Claude Code(Anthropic): 자료 조사·분석, 수집 스크립트와 화면 코드 작성, 문서 초안
- Gemini(Google): 아이디어 검토 단계의 의견 비교
- 주제 결정과 최종 판단은 만든 사람이 했습니다.
