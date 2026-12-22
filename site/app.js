// AI가 권한 책 vs 우리 아이들이 빌린 책 — 화면 그리기
// 자료는 data/data.json 하나(수집 스크립트가 만듦). API 키는 화면에 없다.
"use strict";

const DATA_URL = "data/data.json";
const AI_LIST_STEP = 20;
const PICK_COUNT = 5;
const TOP_COUNT = 10;
const SLOW_MS = 5000;
const NATIONAL = "all";

const MODEL_LABELS = [
  ["anthropic/", "Claude"],
  ["google/gemini", "Gemini"],
  ["openai/", "ChatGPT"],
  ["serpapi/google-ai-overview", "구글 AI 개요"],
  ["serpapi/google-ai-mode", "구글 AI 모드"],
  ["serpapi/bing", "빙 코파일럿"],
  ["serpapi/naver-ai-mode", "네이버 AI탭"],
  ["serpapi/naver-ai-overview", "네이버 AI 브리핑"],
];

const state = { data: null, age: "baby", region: NATIONAL, aiShown: AI_LIST_STEP };
const $ = (id) => document.getElementById(id);

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") node.className = v;
    else if (k === "text") node.textContent = v;
    else node.setAttribute(k, v);
  }
  for (const c of children) if (c != null) node.append(c);
  return node;
}

const modelLabel = (id) => (MODEL_LABELS.find(([p]) => id.startsWith(p)) || [null, id])[1];
const num = (n) => Number(n).toLocaleString("ko-KR");
const aiModelsOf = (book) => [...new Set(book.by.map((b) => b.model))];
const currentAge = () => state.data.ages.find((a) => a.id === state.age) || state.data.ages[0];

/** 받침에 따라 은/는: 서울은, 제주는 */
function withTopic(word) {
  const code = word.charCodeAt(word.length - 1) - 0xac00;
  return word + (code >= 0 && code % 28 ? "은" : "는");
}

/** 고른 지역. 정보나루가 자료를 주지 않은 지역은 전국으로 대신한다. */
function currentRegion() {
  const regions = currentAge().regions;
  const picked = regions[state.region] || regions[NATIONAL];
  return picked.loans.length ? { ...picked, missing: null } : { ...regions[NATIONAL], missing: picked.name };
}

// ---------- 조각 ----------

function bookTitle(book) {
  const name = `『${book.name}』`;
  return el("span", { class: "t" }, book.url ? el("a", { href: book.url, target: "_blank", rel: "noopener", text: name }) : name,
    withVolume(book) && el("b", { class: "vol", text: ` ${withVolume(book)}` }));
}

function cover(book, cls) {
  // 정보나루가 준 표지 주소. 없거나 못 불러오면 제목을 적은 빈 표지로 바꾼다.
  const blank = () => el("span", { class: `${cls} cover-empty`, "aria-hidden": "true", text: book.name });
  if (!book.image) return blank();
  const img = el("img", { class: cls, src: book.image.replace(/^http:/, "https:"), alt: "", loading: "lazy", referrerpolicy: "no-referrer" });
  img.addEventListener("error", () => img.replaceWith(blank()));
  return img;
}

function addButton(book) {
  const on = note.has(book);
  const b = el("button", { class: "add", "aria-pressed": String(on), "aria-label": `『${book.name}』 ${withVolume(book)} ${on ? "쪽지에서 빼기" : "쪽지에 담기"}`, text: on ? "담음" : "담기" });
  b.addEventListener("click", () => { note.toggle(book); update(); });
  return b;
}

const withVolume = (b) => (b.vol ? `${b.vol}권` : "");
const unsaid = (b) => !(b.ai.length || b.ai_past.length || b.ai_series.length || b.ai_unsure);

function loanMeta(b) {
  return [b.author, `${num(b.loans)}건`, b.more && `같은 시리즈 ${b.more}권도 200권 안`].filter(Boolean).join(" · ");
}

/** AI가 이 책을 말했는지 한 줄로. */
function aiLine(b) {
  const names = (ids) => ids.map(modelLabel).join(", ");
  if (b.ai.length) return `AI도 이번 주 말함: ${names(b.ai)}`;
  if (b.ai_past.length) return `이번 주엔 없고 앞선 3주에 말함: ${names(b.ai_past)}`;
  if (b.ai_series.length) return `AI는 같은 시리즈의 다른 책을 말함: ${b.ai_series.map((n) => `『${n}』`).join(", ")}`;
  if (b.ai_unsure) return "AI 답에 같은 이름이 있지만 같은 책인지 확인하지 못함";
  return `${state.data.meta.weeks.length}주 동안 AI 답에 없음`;
}

// ---------- 그리기 ----------

function renderControls() {
  const seg = $("ageButtons");
  seg.replaceChildren(...state.data.ages.map((a) => {
    const b = el("button", { role: "radio", "aria-checked": String(a.id === state.age), text: a.label });
    b.addEventListener("click", () => { state.age = a.id; state.aiShown = AI_LIST_STEP; update(); });
    return b;
  }));
  const sel = $("regionSelect");
  if (!sel.options.length) {
    for (const [code, r] of Object.entries(currentAge().regions)) sel.append(el("option", { value: code, text: r.name }));
    sel.addEventListener("change", () => { state.region = sel.value; state.aiShown = AI_LIST_STEP; update(); });
  }
  sel.value = state.region;
}

function renderFinding(age, region) {
  const none = region.loans.slice(0, TOP_COUNT).filter(unsaid).length;
  const weeks = state.data.meta.weeks.length;
  $("finding").replaceChildren(`${region.name} 아이들이 많이 빌린 책 ${TOP_COUNT}종,`, el("br"),
    none === TOP_COUNT ? `${weeks}주 동안 AI 답에 한 종도 없었습니다` : none ? `그중 ${none}종은 ${weeks}주 동안 AI 답에 없었습니다` : "모두 AI 답에 나온 책이나 시리즈입니다");
  const m = state.data.meta;
  $("basis").textContent = `AI 답 ${age.answers}개(${m.weeks[0]} 주부터 ${m.weeks[weeks - 1]} 주까지 ${weeks}번 측정) · 도서관 대출 ${m.loan_period[0]} ~ ${m.loan_period[1]}`;
}

function renderWarn(region) {
  const warn = $("regionWarn");
  let text = "";
  if (region.missing) text = `정보나루가 이번에 ${region.missing}의 인기대출 자료를 주지 않아 전국 기록을 보여 드립니다.`;
  else if (region.low) text = `${withTopic(region.name)} 이 나이의 대출 기록이 적습니다. 아래 목록의 마지막 책이 ${region.last_loans}건이라 한두 건에도 순위가 바뀌니 전국도 함께 보세요.`;
  warn.textContent = text;
  warn.hidden = !text;
}

function renderPicks(age, region) {
  const picks = region.loans.filter(unsaid).slice(0, PICK_COUNT);
  $("picksTitle").textContent = `${state.data.meta.weeks.length}주 동안 AI 답에 없던, ${region.name} 또래가 많이 빌린 책`;
  $("picksSub").textContent = `${age.label} 책을 물은 질문 ${age.questions.length}개에 AI가 ${state.data.meta.weeks.length}주 동안 내놓은 답 ${age.answers}개와 견줬습니다. 같은 시리즈가 나온 책도 뺐습니다.`;
  $("picks").replaceChildren(...picks.map((b) => el("li", { class: "pick" }, cover(b, "pick-cover"),
    el("div", { class: "pick-body" }, bookTitle(b), el("span", { class: "m", text: b.author }),
      el("span", { class: "m", text: `${region.name} 대출 ${b.rank}위 · ${num(b.loans)}건` })), addButton(b))));
  $("picksSection").hidden = !picks.length;
}

function renderNote() {
  const n = note.items.length;
  $("note").hidden = !n;
  $("noteLink").hidden = !n;
  $("noteLink").textContent = `빌릴 책 ${n}권`;
  $("noteSub").textContent = "분류 번호는 책꽂이를 찾는 실마리입니다. 도서관마다 붙인 번호가 조금 다를 수 있습니다. 책 이름을 누르면 정보나루에서 소장 도서관을 찾을 수 있습니다.";
  $("noteList").replaceChildren(...note.items.map((b) => el("li", {},
    el("div", {}, bookTitle(b), el("div", { class: "m", text: [b.author, b.class_no && `분류 ${b.class_no}`].filter(Boolean).join(" · ") })),
    addButton(b))));
}

function renderLoanList(age, region) {
  const [s, e] = state.data.meta.loan_period;
  $("loanTitle").textContent = `${region.name} 또래가 많이 빌린 책`;
  $("loanSub").textContent = `${age.label}, ${s} ~ ${e}. 숫자는 정보나루 순위이고, 건너뛴 순위는 같은 시리즈의 다른 권이거나 어린이 책이 아닌 책입니다.`;
  $("loanList").replaceChildren(...region.loans.map((b) => el("li", { class: "book" },
    el("span", { class: "callno", text: b.rank }), cover(b, "thumb"),
    el("div", {}, bookTitle(b), el("div", { class: "m", text: loanMeta(b) }),
      el("div", { class: unsaid(b) ? "who-ai none" : "who-ai", text: aiLine(b) })),
    addButton(b))));
}

function aiRow(b, region) {
  const rank = region.ai_rank[b.key];
  const where = el("div", { class: "who-ai" },
    rank ? el("span", { class: "lib", text: `${region.name} 대출 ${rank}위` })
      : b.found ? `${region.name}에서 많이 빌린 200권 밖` : "도서관 자료에서 어느 책인지 확인하지 못함",
    ` · ${aiModelsOf(b).map(modelLabel).join(", ")}`);
  const seen = Math.max(...b.by.map((x) => x.mentions4w || 0));
  const trials = Math.max(...b.by.map((x) => x.trials4w || 0));
  const meta = [b.author, b.found && b.name_only && "AI 답에 지은이가 없어 책 이름으로 이음", b.said && `AI 답에는 『${b.said}』`,
    trials && `지난 ${trials}번 측정 중 ${seen}번 나옴`].filter(Boolean).join(" · ");
  return el("li", { class: "book" }, el("span", { class: "rk", "aria-hidden": "true", text: "·" }), cover(b, "thumb"),
    el("div", {}, bookTitle(b), el("div", { class: "m", text: meta }), where), b.found ? addButton(b) : null);
}

function renderAiList(age, region) {
  const rankOf = (b) => region.ai_rank[b.key] || (b.found ? 1e6 : 1e7);
  const sorted = [...age.ai_books].sort((a, b) => rankOf(a) - rankOf(b) || aiModelsOf(b).length - aiModelsOf(a).length);
  const inside = sorted.filter((b) => region.ai_rank[b.key]).length;
  $("aiSub").textContent = `이번 주 AI 여섯 곳이 말한 ${sorted.length}종 가운데 ${region.name} 또래가 많이 빌린 200권 안에 든 책은 ${inside}종입니다. 그 책부터 놓았습니다.`;
  $("aiList").replaceChildren(...sorted.slice(0, state.aiShown).map((b) => aiRow(b, region)));
  renderSources(age);
  $("moreAi").hidden = sorted.length <= state.aiShown;
  $("moreAi").textContent = `더 보기 (${sorted.length - state.aiShown}종 남음)`;
}

/** AI가 근거로 든 누리집 종류(GenRank citations). 서비스마다 가장 많은 것 하나. */
function renderSources(age) {
  const types = state.data.meta.citation_types;
  const rows = state.data.models.map((m) => {
    const counts = Object.entries(age.sources[m.id] || {});
    const total = counts.reduce((sum, [, n]) => sum + n, 0);
    const most = Math.max(0, ...counts.map(([, n]) => n));
    const top = counts.filter(([, n]) => n === most).map(([t]) => types[t] || t).join("·");
    return el("li", { text: total ? `${modelLabel(m.id)}: ${top} (근거 ${total}곳 중 ${most}곳)` : `${modelLabel(m.id)}: 근거로 든 곳 없음` });
  });
  $("sources").replaceChildren(...rows);
}

function renderFoot() {
  const m = state.data.meta;
  $("footMeta").textContent = `AI 답 측정 주: ${m.week} 주 (GenRank 측정 방법 ${m.methodology}) · 대출 기간: ${m.loan_period[0]} ~ ${m.loan_period[1]} · 자료 갱신: ${m.built}`;
}

function update() {
  const age = currentAge();
  const region = currentRegion();
  renderControls();
  renderFinding(age, region);
  renderWarn(region);
  renderPicks(age, region);
  renderNote();
  renderLoanList(age, region);
  renderAiList(age, region);
  $("lists").hidden = false;
  const url = new URL(location.href);
  url.searchParams.set("age", state.age);
  url.searchParams.set("region", state.region);
  history.replaceState(null, "", url);
}

async function sendNote() {
  const text = `${note.text()}\n\n${location.href.split("#")[0]}`;
  const msg = $("noteMsg");
  try {
    if (navigator.share) await navigator.share({ title: "도서관에서 빌릴 책", text });
    else { await navigator.clipboard.writeText(text); msg.textContent = "쪽지를 복사했습니다. 메신저에 붙여 넣으세요."; }
  } catch (e) {
    if (e.name !== "AbortError") msg.textContent = "보내지 못했습니다. 화면을 저장해 가져가세요.";
  }
}

// ---------- 시작 ----------

function showError(reason) {
  const retry = el("button", { class: "more", text: "다시 불러오기" });
  retry.addEventListener("click", () => location.reload());
  $("status").classList.add("error");
  $("status").replaceChildren(el("p", { text: `자료를 불러오지 못했습니다. ${reason}` }), retry);
}

async function loadData() {
  let res;
  try { res = await fetch(DATA_URL, { cache: "no-cache" }); } catch (e) { throw new Error("인터넷 연결을 확인해 주세요."); }
  if (!res.ok) throw new Error(`서버가 응답하지 않습니다(${res.status}).`);
  let data;
  try { data = await res.json(); } catch (e) { throw new Error("자료가 깨져 있습니다."); }
  if (!data.ages || !data.ages.length) throw new Error("자료가 비어 있습니다.");
  return data;
}

async function start() {
  const slow = setTimeout(() => { $("status").textContent = "응답이 늦어지고 있습니다. 조금만 기다려 주세요…"; }, SLOW_MS);
  try { state.data = await loadData(); } catch (e) { showError(e.message); return; } finally { clearTimeout(slow); }
  $("status").hidden = true;
  const params = new URLSearchParams(location.search);
  if (state.data.ages.some((a) => a.id === params.get("age"))) state.age = params.get("age");
  if (currentAge().regions[params.get("region")]) state.region = params.get("region");
  note.load();
  $("moreAi").addEventListener("click", () => { state.aiShown += AI_LIST_STEP; renderAiList(currentAge(), currentRegion()); });
  $("noteSend").addEventListener("click", sendNote);
  $("noteClear").addEventListener("click", () => { note.clear(); $("noteMsg").textContent = ""; update(); });
  renderFoot();
  update();
}

start();
