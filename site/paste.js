// 'AI에게 받은 책 목록 확인하기' 화면. 글은 이 브라우저 안에서만 다루고 어디에도 보내지 않는다
"use strict";

const SHOW_ALL = 8;  // 이만큼까지는 접지 않고 모두 보여 준다
const pasted = { text: "", index: null };  // 지역·나이를 바꿔도 붙여 넣은 글로 다시 확인한다

async function loadIndex() {
  if (pasted.index) return pasted.index;
  const stop = new AbortController();
  const giveUp = setTimeout(() => stop.abort(), GIVE_UP_MS);
  try {
    const res = await fetch(`${document.querySelector(".shell").dataset.root}data/books.json`, { signal: stop.signal });
    if (!res.ok) throw new Error(`응답 ${res.status}`);
    pasted.index = openIndex(await res.json());
    return pasted.index;
  } finally { clearTimeout(giveUp); }
}

/** 결과 한 줄의 설명. 순위가 없으면 '없다'고 하지 않고 200권 밖이라고만 적는다. */
function pasteNote(r, place, first) {
  if (r.kind === "lost") return "AI가 권한 적이 있지만 도서관과 서점에서 찾지 못한 이름입니다. 찾으러 가기 전에 꼭 확인하세요.";
  if (r.kind === "none") return "이름이 틀렸거나 또래가 많이 빌리지 않은 책입니다. 도서관에서 먼저 찾아보세요.";
  const loan = (l) => `${l.rank}위${l.loans ? ` · ${l.loans.toLocaleString()}건` : ""}`;
  const where = r.local ? `${place} 대출 ${loan(r.local)}` : r.whole ? `${place}에서는 200권 밖, 전국 대출 ${loan(r.whole)}` : `${place}에서 많이 빌린 200권 밖`;
  return first ? `${first} ${where}` : where;
}

function pasteRow(r, place) {
  const found = r.book && r.kind !== "similar";
  const said = `『${r.name}』`;
  const first = { wrong: "AI가 이름을 틀리게 불렀습니다.", start: `AI는 ${said}라고만 적었습니다. 그중 많이 빌린 책입니다.`,
    similar: `이름이 비슷한 책: 『${r.book ? r.book.n : ""}』. 이 책이 맞는지 확인하세요.` }[r.kind];
  const loan = r.local || r.whole;
  const book = r.book ? { name: r.book.n, vol: (loan && loan.vol) || "", author: r.book.a, class_no: r.book.c, url: r.book.u } : { name: r.name, vol: "", author: "", class_no: "", url: "" };
  const title = r.kind === "similar" || !r.book ? r.name : r.book.n;
  const name = found && r.book.u ? el("a", { class: "t", href: r.book.u, target: "_blank", rel: "noopener" }, title) : el("span", { class: "t" }, title);
  const text = el("div", {}, ...(r.kind === "wrong" ? [el("s", {}, r.name), " "] : []), name,
    el("small", {}, r.kind === "similar" ? first : [r.book && r.book.a, pasteNote(r, place, r.kind === "similar" ? "" : first)].filter(Boolean).join(" · ")));
  const add = el("button", { type: "button", class: "add", "aria-pressed": "false", "data-book": JSON.stringify(book), "aria-label": `『${book.name}』 대출 카드에 적기` }, "담기");
  return el("li", { class: r.local ? "in" : r.kind }, el("span", { class: "no" }, r.local ? `${r.local.rank}위` : "–"), text, ...(r.kind === "lost" ? [] : [add]));
}

/** 또래가 많이 빌린 책과 이름을 확인할 책은 바로 보이고, 나머지는 접어 둔다. 책이 적으면 모두 펼친다. */
function pasteGroups(results, place) {
  const rows = (list) => el("ul", { class: "rows" }, ...list.map((r) => pasteRow(r, place)));
  const first = results.filter((r) => r.local || ["wrong", "similar", "lost"].includes(r.kind));
  const groups = [["또래 200권 밖의 책", results.filter((r) => !first.includes(r) && r.kind !== "none")], ["도서관 자료에서 찾지 못한 책", results.filter((r) => r.kind === "none")]];
  const folded = groups.filter(([, list]) => list.length).map(([title, list]) => {
    const box = el("details", {}, el("summary", {}, `${title} ${list.length}권`), rows(list));
    box.open = results.length <= SHOW_ALL;
    return box;
  });
  return [...(first.length ? [rows(first)] : []), ...folded];
}

function showPaste(results, place, who) {
  const box = $("pasteResult");
  if (!results.length) {
    box.replaceChildren(el("p", { class: "warn" }, "붙여 넣은 글에서 책 이름을 찾지 못했습니다. 책 이름을 한 줄에 하나씩 적어 다시 눌러 주세요."));
    return;
  }
  const popular = results.filter((r) => r.local);
  const wrong = results.filter((r) => r.kind === "wrong");
  const order = (r) => (r.local ? r.local.rank : r.kind === "lost" ? 900 : r.kind === "wrong" ? 1000 : r.whole ? 1000 + r.whole.rank : r.kind === "none" ? 9000 : 5000);
  const title = popular.length ? `${results.length}권 중 ${popular.length}권은 ${place} ${who}도 많이 빌린 책입니다` : `${results.length}권 가운데 ${place} ${who} 인기 대출 200권에 든 책은 없습니다`;
  const all = el("button", { type: "button", class: "button" }, `또래가 빌린 ${popular.length}권 모두 담기`);
  all.addEventListener("click", () => {
    box.querySelectorAll(".in .add").forEach((b) => { const book = JSON.parse(b.dataset.book); if (!card.has(book)) card.toggle(book); });
    drawCard();
  });
  box.replaceChildren(el("h3", { tabindex: "-1" }, title),
    ...(wrong.length ? [el("p", {}, `이름이 틀린 책 ${wrong.length}권은 바른 이름으로 고쳐 두었습니다.`)] : []),
    ...(popular.length > 1 ? [all] : []),
    ...pasteGroups([...results].sort((a, b) => order(a) - order(b)), place),
    el("p", { class: "basis" }, `도서관 정보나루에서 ${place} 또래가 많이 빌린 200권과 견줬습니다. 순위가 없다고 나쁜 책은 아닙니다. 이 목록에 빠진 ${place} 인기 책은 바로 위에 있습니다.`));
  drawCard();
}

async function runPaste(focus) {
  const box = $("pasteBox");
  pasted.text = $("pasteText").value;
  if (!pasted.text.trim()) { $("pasteText").focus(); return; }
  try {
    const index = await loadIndex();
    if (!box.isConnected) return;  // 기다리는 사이 지역을 바꿨으면 새 화면에서 다시 확인한다
    showPaste(checkAnswer(pasted.text, index, box.dataset.age, box.dataset.code), box.dataset.place, box.dataset.who);
    if (focus) { const h = $("pasteResult").querySelector("h3"); if (h) { h.focus({ preventScroll: true }); h.scrollIntoView({ block: "start" }); } }
  } catch (e) {
    $("pasteResult").replaceChildren(el("p", { class: "warn" }, "책 자료를 불러오지 못했습니다. 인터넷 연결을 확인하고 ‘확인하기’를 다시 눌러 주세요. 적은 글은 그대로 있습니다."));
  }
}

function startPaste() {
  if (!$("pasteBox")) return;
  $("pasteBox").addEventListener("submit", (e) => { e.preventDefault(); runPaste(true); });
  $("pasteExample").addEventListener("click", () => { $("pasteText").value = JSON.parse($("pasteExample").dataset.books).join("\n"); runPaste(true); });
  if (pasted.text) { $("pasteText").value = pasted.text; runPaste(false); }
}
