// 붙여 넣은 AI 답에서 책 이름을 찾아 도서관 대출 자료와 잇는다. 화면 없이도 돌 수 있게 따로 두었다(시험: node collect/paste_test.js)
"use strict";

const PASTE = {
  maxTitle: 30,     // 따옴표 없는 줄에서 이보다 긴 글은 책 이름이 아니라 설명으로 본다
  minPrefix: 3,     // 이름 앞부분만 적은 책(시리즈)을 찾을 때 필요한 글자 수
  similar: 0.75,    // 이만큼 닮으면 '비슷한 이름'으로 알린다
  maxText: 20000,
};
const BRACKETS = /『([^』]+)』|《([^》]+)》|「([^」]+)」|〈([^〉]+)〉|<([^<>]{2,40})>/g;
const LIST_MARK = /^(?:[-*•·▪◦‣]|\d{1,2}[.)]|[①-⑳])\s+|^[①-⑳]/;
const LABEL = /^(?:내용|특징|추천|이유|대상|연령|나이|저자|지은이|글|그림|출판사|장르|주제|포인트|활용|팁|줄거리|난이도|분야|참고|효과|읽기)[^:：]{0,8}[:：]/;
const NOT_BOOK = /^[\d~,\s]*\d\s*(?:세|개월|학년)|연령|개월 수|목적$|분위기$|주제$|서점$|^전자책|추천\s*(?:도서|그림책|목록|시리즈)|고르는|특징$|^초등\s*[저중고]학년|학년$|장르$|분야$/;  // 목록 모양이지만 책 이름이 아닌 줄
const SENTENCE_END = /(?:니다|세요|어요|아요|에요|예요|해요|까요|지요|죠|한다|된다|이다)[.!?~]*$/;

/** collect/titles.py의 normalize와 같은 규칙: 부제·괄호·권 번호를 떼고 글자만 남긴다. */
function normalizeTitle(title) {
  const sound = { 져: "저", 죠: "조", 쥬: "주", 쟈: "자", 쳐: "처", 쵸: "초", 츄: "추", 챠: "차" };
  let t = title.replace(/[《》「」『』]/g, "").trim().replace(/[져죠쥬쟈쳐쵸츄챠]/g, (c) => sound[c]);
  t = t.replace(/^\(([^)]*)\)\s*/, "$1 ");
  t = t.split(/\s[:=\-–]|[:(（[]/)[0].replace(/시리즈|전집/g, "").replace(/[^0-9a-zA-Z가-힣ㄱ-ㅎ]/g, "");
  return t.replace(/(\D)\d+권?$/, "$1").toLowerCase();
}

function similarity(a, b) {
  let row = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i += 1) {
    const next = [i];
    for (let j = 1; j <= b.length; j += 1) next[j] = Math.min(row[j] + 1, next[j - 1] + 1, row[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
    row = next;
  }
  return 1 - row[b.length] / Math.max(a.length, b.length);
}

/** 찾아보기 표를 이름으로 빨리 찾게 만든다. */
function openIndex(data) {
  const byName = new Map();
  for (const book of data.books) {
    const key = normalizeTitle(book.n);
    if (!byName.has(key)) byName.set(key, []);
    byName.get(key).push(book);
  }
  return { byName, names: data.names, lost: data.lost, known: (key) => byName.has(key) || Object.hasOwn(data.names, key) || Object.hasOwn(data.lost, key) };
}

/** 한 줄의 앞부분에서 표에 있는 가장 긴 책 이름: '흔한남매 시리즈는 생활 속…' → '흔한남매 시리즈'. */
function knownStart(line, index) {
  const words = line.split(/\s+/).slice(0, 10);
  for (let n = words.length; n > 0; n -= 1) {
    const text = words.slice(0, n).join(" ");
    for (const name of [text, text.replace(/(?:은|는|이|가|을|를|와|과|의|도)$/, "")]) {
      const key = normalizeTitle(name);
      if (key.length >= PASTE.minPrefix && index.known(key)) return name;
    }
  }
  return "";
}

/** 글에서 책 이름 후보를 순서대로. 책 이름 표시(『』 등)가 있는 글이면 그것을 믿고, 없으면 목록 줄의 앞부분을 본다. */
function findTitles(text, index) {
  const lines = text.slice(0, PASTE.maxText).replace(/\[([^\]]*)\]\(([^)]*)\)/g, "$1").replace(/\[\d+\]/g, "").split(/\n/).map((l) => l.trim()).filter(Boolean);
  const marked = lines.some((l) => [...l.matchAll(BRACKETS)].length);
  const hasList = lines.some((l) => LIST_MARK.test(l.replace(/^#+\s*/, "")));  // 목록이 있으면 목록 밖의 글은 인사말로 본다
  const seen = new Set();
  const found = [];
  const add = (title, line) => {
    const name = title.replace(/\*+|["“”]/g, "").trim();
    const key = normalizeTitle(name);
    if (key && !seen.has(key)) { seen.add(key); found.push({ name, key, line }); }
  };
  for (const line of lines) {
    const inBrackets = [...line.matchAll(BRACKETS)].map((m) => m.slice(1).find(Boolean));
    if (inBrackets.length) { inBrackets.forEach((t) => add(t, line)); continue; }
    const heading = /^#+\s/.test(line);
    const plain = line.replace(/^#+\s*/, "");
    const listed = LIST_MARK.test(plain);
    const bare = plain.replace(LIST_MARK, "").trim();
    const bold = bare.match(/^\*\*(.+?)\*\*/);
    const body = (bold ? bold[1] : bare).replace(/\*+|["“”]/g, "").trim();
    if (!body || LABEL.test(bare.replace(/\*+/g, "")) || (bold && /[:：]$/.test(body) && !index.known(normalizeTitle(body)))) continue;
    const name = body.split(/\s*[:：]\s|\s[-–—|/]\s|[(（]|\s*—\s*|\t/)[0].replace(/[:：,]$/, "").trim();
    const known = index.known(normalizeTitle(name)) ? name : knownStart(body, index);
    if (known) add(known, line);
    else if (!marked && !heading && (listed || (!hasList && lines.every((l) => l.length <= PASTE.maxTitle + 20)))
      && name.length >= 2 && name.length <= PASTE.maxTitle && !SENTENCE_END.test(name) && !NOT_BOOK.test(name)) add(name, line);
  }
  return found;
}

/** 지역·나이의 대출. 시리즈는 건수 없이 순위만 있다. */
function loanOf(book, age, code) {
  const row = book.r[age] && book.r[age][code];
  return row ? { rank: row[0], loans: row[1], vol: row[2] } : null;
}

/** 이름 하나를 책과 잇는다. kind: hit(찾음) / wrong(사람이 확인한 틀린 이름) / start(앞부분이 같음) / similar(비슷함) / lost(세 곳에서 찾지 못한 이름) / none */
function matchTitle(item, index, age, code) {
  if (Object.hasOwn(index.lost, item.key)) return { kind: "lost", book: null };
  const best = (books) => [...books].sort((x, y) => {
    const named = (b) => (b.a && item.line.includes(b.a) ? 0 : 1);  // 같은 이름의 책이 여럿이면 줄에 적힌 지은이를 먼저
    const rank = (b) => (loanOf(b, age, code) || loanOf(b, age, "all") || { rank: 9999 }).rank;
    return named(x) - named(y) || rank(x) - rank(y);
  })[0];
  const alias = Object.hasOwn(index.names, item.key) ? index.names[item.key] : null;
  const exact = index.byName.get(alias ? normalizeTitle(alias.n) : item.key);
  if (exact) return { kind: alias && alias.wrong ? "wrong" : "hit", book: best(exact) };
  if (item.key.length >= PASTE.minPrefix) {
    const starts = [...index.byName].filter(([key]) => key.startsWith(item.key)).flatMap(([, books]) => books);
    if (starts.length) return { kind: "start", book: best(starts) };
  }
  let near = null;
  for (const [key, books] of index.byName) {
    if (Math.abs(key.length - item.key.length) > 3 || item.key.length < 4) continue;
    const score = similarity(item.key, key);
    if (score >= PASTE.similar && (!near || score > near.score)) near = { score, books };
  }
  return near ? { kind: "similar", book: best(near.books) } : { kind: "none", book: null };
}

function checkAnswer(text, index, age, code) {
  return findTitles(text, index).map((item) => {
    const m = matchTitle(item, index, age, code);
    return { ...item, ...m, local: m.book && loanOf(m.book, age, code), whole: m.book && loanOf(m.book, age, "all") };
  });
}

if (typeof module !== "undefined") module.exports = { normalizeTitle, openIndex, findTitles, checkAnswer };
