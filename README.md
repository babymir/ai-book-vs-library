# AI가 권한 책, 우리 아이들이 빌린 책

## 무엇인지

AI에게 아이 책을 추천받은 부모가 도서관에 가기 전에 여는 웹 화면입니다. GenRank.com이 잰 AI 답과 도서관 정보나루의 대출 기록을 엮어, AI가 권했지만 **찾지 못한 책 16권**은 거르고 우리 지역 또래가 **많이 빌렸는데 AI 답에 없던 책**을 골라 대출 카드에 담습니다.

- 화면: https://babymir.github.io/ai-book-vs-library/
- 자세한 설명(책을 잇는 방법, 확인 과정, 한계): [docs/자세한_설명.md](docs/자세한_설명.md)

## 실행 방법

파이썬 3.10 이상이면 되고 따로 설치할 것은 없습니다.

```bash
export GENRANK_API_KEY=...          # 키는 환경변수로만 넣고 저장소에 두지 않음
export DATA4LIBRARY_API_KEY=...
python3 collect/build.py            # GenRank.com API와 정보나루에서 받아 자료와 화면 생성
python3 collect/check.py            # 만든 화면을 원본 응답과 한 줄씩 대조
python3 -m http.server -d site 8765 # http://localhost:8765 에서 확인
bash deploy.sh                      # gh-pages 브랜치로 배포
```

## 쓴 GenRank.com API 경로

[`collect/genrank_api.py`](collect/genrank_api.py)가 아래 두 경로를 부릅니다.

| 경로 | 받는 것 |
|---|---|
| `GET https://www.genrank.com/api/v2/runs` | 측정이 끝난 주 목록. 새 주가 나왔는지 매번 새로 확인 |
| `GET https://www.genrank.com/api/v2/questions/{slug}/results?week=…` | 질문 하나에 대한 AI 6곳의 답 원문(`response_text`)과 답에 나온 책 이름(`entities`) |

- 질문 4개(그림책, 한국 창작 그림책, 필독서, 학습만화)의 최근 4주 답을 받습니다. 첫 주 17건, 그다음 주부터 5건입니다.
- 응답은 `cache/`에 저장해 다시 부르지 않습니다. 화면은 미리 만든 HTML이라 브라우저에서는 API를 부르지 않고 키도 드러나지 않습니다.
- 엮는 외부 데이터: 도서관 정보나루 Open API의 인기대출도서(`loanItemSrch`, 나이·시도별)와 도서 검색(`srchBooks`)

## 누가, 언제 쓰나

방학에 아이(0~5세, 초등) 책을 고르는 부모가 AI에게 추천 목록을 받은 직후, 도서관에 가기 전에 엽니다. 첫 화면에서 책등을 누르거나 '담기'를 누르면 바로 쓸 수 있고, 자료는 매주 월요일에 바뀝니다.

1. **찾지 못한 책 서가**: 빈 책등을 누르면 AI가 한 말과 대신 빌릴 그 작가의 진짜 책이 나옵니다.
2. **AI가 빠뜨린 책 5권**: 고른 지역·나이의 또래가 30일 동안 많이 빌렸는데 4주 AI 답에 없던 책입니다.
3. **받은 답 확인**: ChatGPT나 Gemini의 답을 붙여 넣으면 책마다 또래 대출 순위와 바른 이름을 알려 줍니다.
4. **대출 카드**: 담은 책을 글·그림·인쇄로 들고 도서관에 갑니다.

## 화면마다 다른 주소·제목·공유 그림

전국과 17개 시도 × 두 나이, 질문 4개, 책마다 따로 열리는 주소가 있고 모두 [sitemap.xml](https://babymir.github.io/ai-book-vs-library/sitemap.xml)에 있습니다. 제목·설명·공유 그림(og:image)은 `collect/frame.py`의 `Page.html`이 화면마다 따로 답니다.

| 주소 | title | og:image |
|---|---|---|
| [`/seoul/school/`](https://babymir.github.io/ai-book-vs-library/seoul/school/) | AI 추천에 빠진 서울 초등학생 인기 책 | `share/seoul-school.png` |
| [`/question/must-read/`](https://babymir.github.io/ai-book-vs-library/question/must-read/) | “초등학생 필독서 추천해 줘” AI가 말한 책, 또래는 빌렸을까 | `share/question-must-read.png` |
| [`/not-found/`](https://babymir.github.io/ai-book-vs-library/not-found/) | AI가 권했지만 찾지 못한 어린이책 16권 | `share/not-found.png` |
| `/book/책이름-지은이/` | 책마다 다른 제목과 설명 | `share.png` |

## GenRank.com으로 가는 링크

데이터가 나오는 곳마다 그 데이터가 나온 GenRank.com 질문 페이지 링크와 측정 주를 함께 적습니다(`collect/frame.py`의 `Page.asked`).

| 화면의 데이터 | 옆에 붙은 링크 |
|---|---|
| 찾지 못한 책, AI가 권한 책 | 그 책이 나온 질문. 예: [필독서](https://www.genrank.com/ko-kr/q/books-children-best-general-2), [한국 창작 그림책](https://www.genrank.com/ko-kr/q/books-children-best-general-3) |
| AI 답에 없던 책 | 그 나이에 물은 질문 두 개. 예: [그림책](https://www.genrank.com/ko-kr/q/books-children-best-general), [학습만화](https://www.genrank.com/ko-kr/q/books-children-best-general-4) |
| 책별 화면 | 질문 두 개와 [어린이책 분야](https://www.genrank.com/ko-kr/c/content-books-children) |

## 화면 디자인

도서관에서 보던 물건에서 색을 가져왔습니다. 그라데이션과 이모지는 쓰지 않습니다. 색·글꼴 기본 값은 [`collect/base.css`](collect/base.css)에 있고 화면마다 첫 HTML의 `<style>`에 들어갑니다. 휴대폰 배치는 [`site/style.css`](site/style.css)의 `@media (max-width: 900px)`에 있습니다.

```css
:root { --paper: #faf8f3;  /* 바탕: 종이 */
        --green: #24513c;  /* 책등 */
        --buff:  #f5e6bf;  /* 대출 카드 */
        --red:   #a8321f; } /* 날짜 도장, 'AI 답에 없음', 틀린 이름에만 */
body  { font-family: "Pretendard Variable"; font-size: 16px; line-height: 1.55; word-break: keep-all; }
small { font-size: 14px; }  /* 가장 작은 글자 */
@media (max-width: 900px) { /* 휴대폰: 좌우 여백 20px, 구역 사이 28px, 단추 높이 44px 이상 */ }
```

- **순서**: 거를 책(서가) → 빌릴 책 5권 → 받은 답 확인 → 견줘 본 결과. 서가에는 책 한 권의 이야기만 펼쳐 빌릴 책 5권이 바로 이어지고, 긴 목록은 접어서 맨 뒤에 둡니다.
- **휴대폰**: 책 5권은 표지 104px 옆에 제목·대출 순위·담기를 세로로 놓고, 대출 카드는 화면 아래에 붙은 띠가 됩니다. 담으면 띠에 바로 적히고 누르면 펼쳐집니다.
- **잰 값**(`collect/measure.py`, 화면 4개 × 폭 320~1280px): 옆으로 넘침 0px, 가장 낮은 글자 명암비 6.3:1, 높이 44px보다 작은 단추 없음

![휴대폰 화면 세 장](docs/phone.jpg)
![컴퓨터 화면](docs/desktop.jpg)

(사진에서는 책 표지를 가렸습니다.)

## 견줘 보니 드러난 것 (2026년 12월 20일 측정 주)

- 『다판다 편의점』은 15개 시도 중 **13곳**에서 초등학생 대출 상위 30종에 들었지만, 초등 책을 물은 AI 답 **51개**에는 한 번도 없었습니다.
- AI가 지은이까지 말하며 권한 책 16권은 정보나루·국립중앙도서관·예스24 세 곳에서 찾지 못했습니다(15권은 Gemini, 1권은 구글 AI 개요).
- AI 6곳이 초등학생에게 권한 책 이름 185개 중 112개(61%)는 한 주만 나오고 사라졌습니다.

## 안 될 때

응답이 3초 넘게 늦으면 "응답이 늦어지고 있습니다", 실패하거나 빈 결과면 "불러오지 못했습니다"와 다시 불러오기를 보여 줍니다(`site/app.js`의 `go`). 정보나루 자료가 없는 지역은 알리고 전국 기록을 보여 줍니다.

## 만든 이유

방학 동안 아이에게 권해 줄 책을 찾다가 만들었습니다. AI에게 물어 받은 목록과 도서관에서 아이들이 실제로 빌리는 책이 얼마나 같은지 궁금했습니다.

## 한계와 AI 도구 사용

- '찾지 못한 책'은 2026년 12월 23일에 세 곳에서 찾지 못했다는 뜻이고, '없는 책'이라고 단정하지 않습니다. 많이 빌린 책이 좋은 책이라는 뜻도 아닙니다. 나머지 한계는 [자세한 설명](docs/자세한_설명.md)에 있습니다.
- Claude Code(자료 조사, 코드 작성, 문서 초안), Gemini(아이디어 검토)를 썼고, 주제 결정과 최종 판단은 만든 사람이 했습니다.
