// 책 목록은 이미 HTML에 들어 있다. 여기서는 지역 바꾸기, 대출 카드, 지난 방문과 견주기만 한다.
"use strict";

const SLOW_MS = 3000;      // 이만큼 늦으면 '늦어지고 있습니다'
const GIVE_UP_MS = 15000;  // 이만큼 늦으면 실패로 보고 다시 불러오기를 권한다
const OLD_DAYS = 10;       // 자료가 이보다 오래되면 알린다
const VISIT_KEY = "ai-book-visit";
const $ = (id) => document.getElementById(id);

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  node.append(...children);
  return node;
}

/** 기다림·늦음·실패·오래된 자료를 알린다. 알릴 것이 없으면 비워 둔다. */
function notice(kind, url = "") {
  const [y, m, d] = document.querySelector(".shell").dataset.built.split("-").map(Number);
  const text = {
    loading: ["책을 찾는 중입니다…"],
    slow: ["응답이 늦어지고 있습니다. 조금만 기다려 주세요."],
    error: ["불러오지 못했습니다. 인터넷 연결을 확인하고 ", el("a", { href: url }, "다시 불러오기"), "를 눌러 주세요. 담아 둔 책은 그대로 있습니다."],
    old: [`이 자료는 ${y}년 ${m}월 ${d}일에 만든 것입니다. 새 자료로 바꾸는 일이 늦어지고 있습니다.`],
  }[kind];
  $("notice").replaceChildren(...(text ? [el("p", {}, ...text)] : []));
}

// ---------- 표지 ----------
function watchCovers() {
  const blank = (img) => {
    const box = el("span", { class: `${img.className} blank`, "aria-hidden": "true" }, img.dataset.name);
    img.replaceWith(box);
  };
  document.querySelectorAll("img.cover").forEach((img) => {
    if (img.complete && !img.naturalWidth && img.loading !== "lazy") blank(img);
    img.addEventListener("error", () => blank(img), { once: true });
  });
}

// ---------- 대출 카드 ----------
function cardRow(book) {
  const name = book.url ? el("a", { href: book.url, target: "_blank", rel: "noopener" }, card.title(book)) : card.title(book);
  const remove = el("button", { type: "button", class: "remove", "aria-label": `『${book.name}』 카드에서 지우기` }, "지우기");
  remove.addEventListener("click", () => { card.toggle(book); drawCard(); });
  const stamp = el("button", { type: "button", class: book.read ? "stamp on" : "stamp", "aria-pressed": String(Boolean(book.read)),
    "aria-label": `『${book.name}』 ${book.read ? "읽은 날 지우기" : "읽었어요"}` }, book.read || "읽었어요");
  stamp.addEventListener("click", () => { card.stamp(book); drawCard(); });
  const info = [book.author, book.class_no && `분류 ${book.class_no}`].filter(Boolean).join(" · ");
  return el("tr", {}, el("td", {}, name, el("small", {}, info, " ", remove)), el("td", {}, stamp));
}

function drawCard() {
  const n = card.items.length;
  const read = card.items.filter((b) => b.read).length;
  const empty = () => el("tr", { class: "empty" }, el("td"), el("td"));
  $("cardRows").replaceChildren(...(n ? card.items.map(cardRow) : Array.from({ length: 4 }, empty)));
  $("cardCount").textContent = n;
  $("cardBarCount").textContent = n;
  $("cardLast").textContent = n ? `『${card.title(card.items[n - 1])}』` : "담은 책이 여기에 적힙니다";
  $("cardHint").hidden = n > 0;
  $("cardActions").hidden = !n;
  $("cardSum").hidden = !read;
  $("cardSum").textContent = `지금까지 ${read}권을 읽었습니다.`;
  document.querySelectorAll(".add").forEach((b) => {
    const on = card.has(JSON.parse(b.dataset.book));
    b.setAttribute("aria-pressed", String(on));
    b.textContent = on ? "담음" : "담기";
  });
}

/** 휴대폰: 화면 아래 띠를 펼치거나 접는다. 넓은 화면에서는 띠가 보이지 않고 카드가 늘 펼쳐져 있다. */
function openCard(open) {
  $("card").classList.toggle("is-open", open);
  $("cardBar").setAttribute("aria-expanded", String(open));
  $("cardOpen").textContent = open ? "접기" : "펼치기";
}

async function saveImage() {
  try {
    const file = new File([await cardImage(card)], "대출카드.png", { type: "image/png" });
    const phone = matchMedia("(pointer: coarse)").matches;
    if (phone && navigator.canShare && navigator.canShare({ files: [file] })) { await navigator.share({ files: [file] }); return; }
    const link = el("a", { href: URL.createObjectURL(file), download: file.name });
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    $("cardMsg").textContent = "대출 카드를 그림으로 저장했습니다.";
  } catch (e) {
    if (e.name !== "AbortError") $("cardMsg").textContent = "그림을 만들지 못했습니다. ‘가족에게 보내기’로 글을 보내 주세요.";
  }
}

async function sendCard() {
  const text = `${card.text()}\n\n${location.href.split("#")[0]}`;
  try {
    if (navigator.share) await navigator.share({ title: "도서관에서 빌릴 책", text });
    else { await navigator.clipboard.writeText(text); $("cardMsg").textContent = "목록을 복사했습니다. 메신저에 붙여 넣으세요."; }
  } catch (e) {
    if (e.name !== "AbortError") $("cardMsg").textContent = "보내지 못했습니다. 이 화면을 저장해 가져가세요.";
  }
}

// ---------- 지난 방문 뒤로 달라진 것 ----------
function readVisit() {
  try { return JSON.parse(localStorage.getItem(VISIT_KEY) || "{}") || {}; } catch (e) { return {}; }
}

function sinceLastVisit() {
  const line = $("since");
  if (!line) return;
  const { week, root } = document.querySelector(".shell").dataset;
  const place = line.dataset.place;
  const books = JSON.parse(line.dataset.books);
  const visit = readVisit();
  const before = visit.places && visit.places[place];
  if (before && before.week < week) {
    const fresh = books.filter((b) => !before.books.includes(b));
    line.textContent = fresh.length ? `지난번에 보신 뒤로 새로 올라온 책: ${fresh.join(", ")}` : "지난번에 보신 책 다섯 권이 이번 주에도 그대로입니다.";
    line.hidden = false;
  } else if (place === "home" && visit.last && visit.last !== "home") {
    line.replaceChildren("지난번에 보시던 ", el("a", { href: root + visit.last }, `${visit.lastName} 화면`), "으로 바로 갈 수 있습니다.");
    line.hidden = false;
  }
  const select = $("place");
  const age = document.querySelector(".seg [aria-current]").textContent;
  const next = { places: { ...visit.places, [place]: { week, books } }, last: place, lastName: `${select.selectedOptions[0].text} ${age}` };
  try { localStorage.setItem(VISIT_KEY, JSON.stringify(next)); } catch (e) { /* 저장 못 하면 다음에 견주지 못할 뿐이다 */ }
}

// ---------- 찾을 수 없는 책 서가 ----------
/** 책등을 누르면 그 책의 이야기만 보인다. 자바스크립트가 꺼져 있으면 책등이 뒤쪽에 펼쳐 둔 그 책으로 옮겨 간다. */
function startShelf() {
  // 나머지 책의 이야기는 HTML 뒤쪽 구역에 있다. 서가 안으로 옮겨 책등을 누른 자리에서 보이게 한다.
  const rest = $("lostRest"), books = $("lostBooks");
  if (rest && books) { books.append(...rest.querySelectorAll(".lost")); rest.hidden = true; }
  const spines = [...document.querySelectorAll(".spines a")];
  const show = (spine) => {
    spines.forEach((a) => { a.classList.toggle("on", a === spine); a.setAttribute("aria-expanded", String(a === spine)); });
    document.querySelectorAll(".lost").forEach((b) => b.classList.toggle("on", `#${b.id}` === spine.hash));
  };
  spines.forEach((a) => a.addEventListener("click", (e) => {
    if (a.closest(".all-open")) return;  // 따로 여는 화면은 모두 펼쳐 두고 그 자리로 옮겨 간다
    e.preventDefault();
    show(a);
  }));
  if (spines.length && !spines[0].closest(".all-open")) show(spines[0]);
}

// ---------- 지역·나이 바꾸기 ----------
async function go(url, push = true) {
  notice("loading");
  const stop = new AbortController();
  const slow = setTimeout(() => notice("slow"), SLOW_MS);
  const giveUp = setTimeout(() => stop.abort(), GIVE_UP_MS);
  try {
    const res = await fetch(url, { signal: stop.signal });
    if (!res.ok) throw new Error(`응답 ${res.status}`);
    const next = new DOMParser().parseFromString(await res.text(), "text/html");
    const main = next.getElementById("main");
    if (!main || !main.querySelector(".picks li")) throw new Error("책 목록이 비어 있음");
    if (push) history.pushState(null, "", url);
    document.title = next.title;
    document.querySelector(".foot").replaceWith(next.querySelector(".foot"));
    document.querySelector(".brand").setAttribute("href", next.querySelector(".brand").getAttribute("href"));
    document.querySelector(".shell").dataset.root = next.querySelector(".shell").dataset.root;
    $("main").replaceWith(main);
    notice(null);
    startPage();
  } catch (e) {
    const back = $("place") && [...$("place").options].find((o) => o.defaultSelected);
    if (back) back.selected = true; // 실패하면 고른 지역을 보이는 화면과 맞춘다
    notice("error", url);
  } finally {
    clearTimeout(slow);
    clearTimeout(giveUp);
  }
}

function startPage() {
  watchCovers();
  startPaste();
  startShelf();
  drawCard();
  sinceLastVisit();
  if ($("place")) $("place").addEventListener("change", (e) => go(new URL(e.target.value, location.href).href));
  document.querySelectorAll(".seg a").forEach((a) => a.addEventListener("click", (e) => { e.preventDefault(); go(a.href); }));
}

document.addEventListener("click", (e) => {
  const add = e.target.closest(".add");
  if (add) { card.toggle(JSON.parse(add.dataset.book)); drawCard(); }
  else if (e.target.isConnected && !e.target.closest(".card")) openCard(false);
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && $("card").classList.contains("is-open")) { openCard(false); $("cardBar").focus(); }
});
$("cardBar").addEventListener("click", () => openCard(!$("card").classList.contains("is-open")));
$("cardImage").addEventListener("click", saveImage);
$("cardPrint").addEventListener("click", () => window.print());
window.addEventListener("popstate", () => { if ($("place")) go(location.href, false); });
$("cardSend").addEventListener("click", sendCard);
$("cardClear").addEventListener("click", () => {
  if (!confirm("대출 카드를 비울까요? 읽은 날도 함께 지워집니다.")) return;
  card.clear(); $("cardMsg").textContent = ""; drawCard();
});
const age = (Date.now() - new Date(document.querySelector(".shell").dataset.built)) / 86400000;
if (age >= OLD_DAYS) notice("old");
card.load();
startPage();
