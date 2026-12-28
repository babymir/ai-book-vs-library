# AI가 권한 책, 우리 아이들이 빌린 책

## 무엇인지

아이와 도서관을 오가는 부모가 쓰는 **대출 카드**입니다. GenRank.com이 잰 AI 답과 도서관 정보나루의 대출 기록을 엮어, 우리 지역 또래가 **많이 빌렸는데 AI 답에 없던 책**을 담고, 반납일을 챙기고, 다 읽은 책에 도장을 찍으면 **AI가 말하지 않은 다음 책**으로 이어 줍니다. AI가 권했지만 **찾지 못한 책 16권**은 미리 걸러 둡니다.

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
- 엮는 외부 데이터(도서관 정보나루 Open API): 나이·시도별 인기대출(`loanItemSrch`), 도서 검색(`srchBooks`), 함께 빌린 책(`usageAnalysisList`)

## 누가, 언제 쓰고 왜 다시 오나

방학에 아이(0~5세, 초등) 책을 고르는 부모가 도서관에 가기 전에 엽니다. 첫 화면에서 '담기'를 누르면 바로 쓸 수 있습니다.

1. **담기**: AI가 빠뜨린 책 5권, 또는 찾지 못한 책 대신 빌릴 그 작가의 진짜 책을 담습니다. ChatGPT의 답을 붙여 넣어 이름과 또래 대출 순위를 확인할 수도 있습니다.
2. **오늘 빌렸어요**: 반납일이 14일 뒤로 적히고(고칠 수 있음), 다시 열면 카드에 "반납까지 3일"이 보입니다.
3. **읽었어요**: 날짜 도장을 찍으면 함께 많이 빌렸고 AI는 말하지 않은 책이 최대 3권 나옵니다. 예: 『미래 헌책방』 → 『무지개 목욕탕』, 『후덜덜 식당』. 담으면 다음 도서관 가는 날로 이어집니다.
4. 자료는 매주 월요일에 바뀌고, 지난번에 본 뒤 새로 올라온 책을 알려 줍니다.

카드는 이 브라우저에만 저장합니다(`site/card.js`, `collect/next_books.py`).

## 화면마다 다른 주소·제목·공유 그림

화면 578개가 따로 열리고 모두 [sitemap.xml](https://babymir.github.io/ai-book-vs-library/sitemap.xml)에 있습니다. `collect/frame.py`의 `Page.html`이 화면마다 답니다.

```python
<title>{escape(title)}</title>
<meta name="description" content="{escape(description)}">
<meta property="og:image" content="{SITE_URL}{share_image(self.path, self.meta["built"])}">
```

| 주소 | 만들어진 title | og:image |
|---|---|---|
| [`/seoul/school/`](https://babymir.github.io/ai-book-vs-library/seoul/school/) | AI 추천에 빠진 서울 초등학생 인기 책 | `share/seoul-school.png` |
| [`/question/must-read/`](https://babymir.github.io/ai-book-vs-library/question/must-read/) | “초등학생 필독서 추천해 줘” AI가 말한 책, 또래는 빌렸을까 | `share/question-must-read.png` |
| [`/not-found/`](https://babymir.github.io/ai-book-vs-library/not-found/) | AI가 권했지만 찾지 못한 어린이책 16권 | `share/not-found.png` |
| [`/book/미래헌책방-강효미/`](https://babymir.github.io/ai-book-vs-library/book/%EB%AF%B8%EB%9E%98%ED%97%8C%EC%B1%85%EB%B0%A9-%EA%B0%95%ED%9A%A8%EB%AF%B8/) | 『미래 헌책방』 AI는 말했을까, 또래는 빌렸을까 | `share.png` |

## GenRank.com으로 가는 링크

책마다 바로 아래에 그 데이터가 나온 GenRank.com 질문 페이지 링크가 있습니다(`Page.asked`). AI가 말한 책은 그 책이 나온 질문으로, AI 답에 없던 책은 그 나이에 물은 두 질문으로 갑니다: [그림책](https://www.genrank.com/ko-kr/q/books-children-best-general), [한국 창작 그림책](https://www.genrank.com/ko-kr/q/books-children-best-general-3), [필독서](https://www.genrank.com/ko-kr/q/books-children-best-general-2), [학습만화](https://www.genrank.com/ko-kr/q/books-children-best-general-4).

## 화면 디자인

도서관 물건에서 색을 가져왔습니다: 종이 `#faf8f3`, 책등 `#24513c`, 대출 카드 `#f5e6bf`, 날짜 도장 `#a8321f`. 그라데이션과 이모지는 없습니다. 휴대폰 배치는 `site/style.css`에 있습니다(발췌).

```css
@media (max-width: 900px) {
  .hero h1 { font-size: 28px; line-height: 1.3; }
  .picks li { grid-template: "cover text" 1fr "cover add" auto / 104px 1fr; gap: 0 16px; padding: 16px 0; }
  .picks .add { grid-area: add; min-width: 104px; min-height: 48px; }
  .js .card { position: fixed; left: 0; right: 0; bottom: 0; }  /* 대출 카드는 화면 아래 띠 */
}
```

| 390×844 휴대폰에서 잰 위치 | 위에서 | 크기 |
|---|---|---|
| 제목(28px 굵게, 3줄) | 80px | 350×109 |
| 나이·사는 곳 고르기 | 267px | 높이 50 |
| 찾지 못한 책 서가 | 573px | 책등 48×176 |
| 대출 카드 띠(늘 보임) | 784px | 390×60 |

폭 320~1280px 모두 옆으로 넘침 0px, 명암비 6.3:1 이상, 본문 16px, 가장 작은 글자 14px, 단추 높이 44px 이상(`collect/measure.py`).

![휴대폰 화면 세 장](docs/phone.jpg)
![컴퓨터 화면](docs/desktop.jpg)

(사진에서는 책 표지를 가렸습니다.)

## 견줘 보니 드러난 것 (2026년 12월 27일 측정 주)

- 『다판다 편의점』은 15개 시도 중 **12곳**에서 초등학생 대출 상위 30종에 들었지만, 초등 책을 물은 AI 답 **48개**에는 한 번도 없었습니다.
- AI가 지은이까지 말하며 권한 책 16권은 정보나루·국립중앙도서관·예스24 세 곳에서 찾지 못했습니다(15권은 Gemini, 1권은 구글 AI 개요).
- AI 6곳이 초등학생에게 권한 책 이름 197개 중 125개(63%)는 한 주만 나오고 사라졌습니다.

## 안 될 때

응답이 3초 넘게 늦으면 "응답이 늦어지고 있습니다", 실패하거나 빈 결과면 "불러오지 못했습니다"와 다시 불러오기를 보여 줍니다(`site/app.js`의 `go`). 정보나루 자료가 없는 지역은 알리고 전국 기록을 보여 줍니다.

## 만든 이유, 한계, AI 도구

- 방학 동안 아이에게 권해 줄 책을 찾다가 만들었습니다.
- '찾지 못한 책'은 2026년 12월 23일에 세 곳에서 찾지 못했다는 뜻이고, '없는 책'이라고 단정하지 않습니다. 많이 빌린 책이 좋은 책이라는 뜻도 아닙니다. 나머지 한계는 [자세한 설명](docs/자세한_설명.md)에 있습니다.
- Claude Code(자료 조사, 코드 작성, 문서 초안), Gemini(아이디어 검토)를 썼고, 주제 결정과 최종 판단은 만든 사람이 했습니다.
