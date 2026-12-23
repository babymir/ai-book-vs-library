// 붙여 넣기 시험: 저장해 둔 실제 AI 답을 그대로 넣어, GenRank가 뽑은 책 이름을 얼마나 찾는지 센다.
// 실행: python3 collect/paste_test_data.py && node collect/paste_test.js
"use strict";
const fs = require("fs");
const path = require("path");
const root = path.join(__dirname, "..");
const { normalizeTitle, openIndex, findTitles } = require(path.join(root, "site/paste_match.js"));
const read = (file) => JSON.parse(fs.readFileSync(path.join(root, file), "utf8"));

const index = openIndex(read("site/data/books.json"));
const different = Object.entries(read("cache/norm_test.json")).filter(([name, key]) => normalizeTitle(name) !== key);
console.log(`이름 다듬기: 파이썬과 다른 것 ${different.length}개`, different.slice(0, 5));

const plain = (t) => t.replace(/\*+/g, "").replace(/^#+\s*/gm, "");  // 화면에서 복사하면 꾸밈 기호가 빠진다
for (const [label, change] of [["원문 그대로", (t) => t], ["꾸밈 기호 뺀 글", plain]]) {
  let want = 0, got = 0, extra = 0, total = 0, inLibrary = 0, linked = 0;
  const missed = [], wrong = [];
  for (const a of read("cache/paste_test.json")) {
    const found = findTitles(change(a.text), index).map((x) => x.key);
    const answers = new Set(a.answer);
    const all = new Set(a.all);
    want += answers.size;
    for (const k of answers) (found.includes(k) ? (got += 1) : missed.push(`${a.model}: ${k}`));
    for (const k of answers) if ((index.known(k) && !Object.hasOwn(index.lost, k))) { inLibrary += 1; if (found.includes(k)) linked += 1; }
    total += found.length;
    for (const k of found) if (!all.has(k)) { extra += 1; wrong.push(`${a.model}: ${k}`); }
  }
  console.log(`${label}: 책 이름 ${want}개 중 ${got}개 찾음(${Math.round((100 * got) / want)}%), 찾은 ${total}개 중 GenRank 목록에 없는 것 ${extra}개`);
  console.log(`  그중 도서관 자료에 있는 책: ${inLibrary}개 중 ${linked}개 찾음(${Math.round((100 * linked) / inLibrary)}%)`);
  if (process.argv.includes("-v")) console.log("못 찾음", missed.slice(0, 60), "\n목록에 없음", wrong.slice(0, 60));
}
