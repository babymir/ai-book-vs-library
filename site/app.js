// AI가 권한 책 vs 우리 아이들이 빌린 책 — 화면 그리기
// 자료는 data/data.json 하나(수집 스크립트가 만듦). API 키는 화면에 없다.
"use strict";

const DATA_URL = "data/data.json";
const REPO_URL = "https://github.com/babymir/ai-book-vs-library";
const AI_LIST_STEP = 20;
const SLOW_MS = 5000;

const MODEL_LABELS = [
  ["anthropic/", "Claude"],
  ["google/gemini", "Gemini"],
  ["openai/", "ChatGPT"],
  ["serpapi/google-ai-overview", "구글 AI 개요"],
  ["serpapi/naver-ai-mode", "네이버 AI탭"],
  ["serpapi/naver-ai-overview", "네이버 AI 브리핑"],
];

const state = { data: null, age: "baby", region: "all", aiShown: AI_LIST_STEP };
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

function modelLabel(id) {
  const hit = MODEL_LABELS.find(([p]) => id.startsWith(p));
  return hit ? hit[1] : id;
}

function median(nums) {
  if (!nums.length) return null;
  const s = [...nums].sort((a, b) => a - b);
  const mid = Math.floor(s.length / 2);
  return s.length % 2 ? s[mid] : Math.round((s[mid - 1] + s[mid]) / 2);
}

function num(n) {
  return Number(n).toLocaleString("ko-KR");
}

function bookLink(name, url) {
  const title = el("span", { class: "t" });
  if (url) title.append(el("a", { href: url, target: "_blank", rel: "noopener", text: `『${name}』` }));
  else title.textContent = `『${name}』`;
  return title;
}

function currentAge() {
  return state.data.ages.find((a) => a.id === state.age) || state.data.ages[0];
}

function aiModelsOf(book) {
  return [...new Set(book.by.map((b) => b.model))];
}

// ---------- 그리기 ----------

function renderControls() {
  const seg = $("ageButtons");
  seg.replaceChildren();
  for (const a of state.data.ages) {
    const b = el("button", { role: "radio", "aria-checked": String(a.id === state.age), text: a.label });
    b.addEventListener("click", () => { state.age = a.id; state.aiShown = AI_LIST_STEP; update(); });
    seg.append(b);
  }
  const sel = $("regionSelect");
  if (!sel.options.length) {
    for (const [code, r] of Object.entries(currentAge().regions)) {
      sel.append(el("option", { value: code, text: r.name }));
    }
    sel.addEventListener("change", () => { state.region = sel.value; state.aiShown = AI_LIST_STEP; update(); });
  }
  sel.value = state.region;
}

function cover(src, name, cls) {
  // 정보나루가 준 표지 주소. 못 불러오면 책등 모양 빈 표지로 바꾼다.
  const fallback = () => el("span", { class: `${cls} cover-empty`, "aria-hidden": "true", text: name.slice(0, 12) });
  if (!src) return fallback();
  const img = el("img", { class: cls, src: src.replace(/^http:/, "https:"), alt: `『${name}』 표지`,
    loading: "lazy", referrerpolicy: "no-referrer" });
  img.addEventListener("error", () => img.replaceWith(fallback()));
  return img;
}

function renderFinding(age, region) {
  const aiYears = age.ai_books.map((b) => b.first_year).filter(Boolean);
  const kidYears = region.loans.map((b) => b.year).filter(Boolean);
  const aiMid = median(aiYears);
  const kidMid = median(kidYears);
  const h1 = $("finding");
  if (!aiMid || !kidMid) {
    h1.textContent = "AI가 권한 책과 우리 아이들이 빌린 책";
    $("findingSub").textContent = "";
    return;
  }
  h1.replaceChildren(`AI는 ${aiMid}년 책을,`, el("br"), `${region.name} 아이들은 ${kidMid}년 책을`);
  const per = state.data.models.map((m) => ({
    m, mid: median(age.ai_books.filter((b) => aiModelsOf(b).includes(m.id)).map((b) => b.first_year).filter(Boolean)),
  })).filter((x) => x.mid).sort((a, b) => a.mid - b.mid);
  const oldest = per[0];
  const newest = per[per.length - 1];
  $("findingSub").textContent = `${age.label} 책을 물었을 때 AI 여섯 곳이 권한 책과, ${region.name} 또래가 지난 ${state.data.meta.loan_days}일 많이 빌린 책이 나온 해의 가운데값입니다. `
    + (oldest && newest ? `가장 옛 책을 권한 곳은 ${modelLabel(oldest.m.id)}(${oldest.mid}년), 가장 요즘 책을 권한 곳은 ${modelLabel(newest.m.id)}(${newest.mid}년)입니다.` : "");
}

function duelCard(label, book, line) {
  return el("figure", { class: "duel-card" },
    cover(book.image, book.name, "duel-cover"),
    el("figcaption", {}, el("span", { class: "duel-label", text: label }), bookLink(book.name, book.url),
      el("span", { class: "duel-line", text: line })));
}

function renderHeadline(age, region) {
  const top = state.data.meta.top_n;
  const books = age.ai_books;
  const inTop = books.filter((b) => (region.ai_rank[b.key] || Infinity) <= top).length;
  const h = $("headline");
  h.replaceChildren();
  h.hidden = false;
  if (!region.loans.length) {
    h.append(el("p", { class: "big", text: `${region.name}의 ${age.label} 대출 기록이 이번 기간에 없습니다.` }));
    return;
  }
  const first = region.loans[0];
  const aiTop = [...books].sort((a, b) =>
    aiModelsOf(b).length - aiModelsOf(a).length || (region.ai_rank[a.key] || 1e9) - (region.ai_rank[b.key] || 1e9))[0];
  const aiTopRank = region.ai_rank[aiTop.key];
  h.append(el("div", { class: "duel" },
    duelCard(`${region.name} 아이들이 가장 많이 빌린 책`, first,
      `대출 ${num(first.loans)}건 · ${first.ai.length ? `AI ${first.ai.length}곳이 권함` : "어느 AI도 권하지 않음"}`),
    duelCard("AI가 가장 여럿 함께 권한 책", aiTop,
      `AI ${aiModelsOf(aiTop).length}곳이 권함 · ${aiTopRank ? `${region.name} 대출 ${aiTopRank}위` : `${region.name} 대출 상위 ${region.groups}종 밖`}`)));
  const none = region.loans.slice(0, 10).filter((b) => !b.ai.length).length;
  const sum = el("p", { class: "duel-sum" });
  sum.append(`AI가 권한 ${books.length}권 가운데 ${region.name} 또래 대출 ${top}위 안에 든 책은 `,
    el("span", { class: "num", text: `${inTop}권` }),
    `. 많이 빌린 10종 가운데 ${none}종은 이번 주 AI 답에 없었습니다.`);
  h.append(sum);
}

const YEAR_FROM = 1985;

function yearX(year, from, to) {
  return Math.min(1, Math.max(0, (year - from) / (to - from)));
}

function yearRow(cls, label, meta, years, from, to) {
  const track = el("div", { class: "ytrack" });
  for (const y of years) track.append(el("span", { class: "tick", style: `left:${(yearX(y, from, to) * 100).toFixed(2)}%` }));
  const mid = median(years);
  if (mid) track.append(el("span", { class: "dot", style: `left:${(yearX(mid, from, to) * 100).toFixed(2)}%`, title: `가운데값 ${mid}년` }));
  return el("div", { class: `yrow ${cls}` }, el("div", { class: "ylabel" }, el("b", { text: label }), el("span", { text: meta })), track);
}

function renderYears(age, region) {
  const top = state.data.meta.top_n;
  const to = Number(state.data.meta.week.slice(0, 4)) + 1;
  const from = YEAR_FROM;
  const box = $("years");
  box.replaceChildren();
  const rows = state.data.models.map((m) => {
    const mine = age.ai_books.filter((b) => aiModelsOf(b).includes(m.id));
    const ys = mine.map((b) => b.first_year).filter(Boolean);
    return { m, mine, ys, mid: median(ys) };
  }).sort((a, b) => (a.mid || 9999) - (b.mid || 9999));
  for (const r of rows) {
    const hit = r.mine.filter((b) => (region.ai_rank[b.key] || Infinity) <= top).length;
    const meta = `${r.mine.length}권 · 가운데 ${r.mid || "—"}년 · ${top}위 안 ${hit}권`;
    box.append(yearRow("", modelLabel(r.m.id), meta, r.ys, from, to));
  }
  const kidYears = region.loans.map((b) => b.year).filter(Boolean);
  const kidMid = median(kidYears);
  box.append(yearRow("kids", `${region.name} 아이들`, `많이 빌린 ${region.loans.length}종 · 가운데 ${kidMid || "—"}년`, kidYears, from, to));
  if (kidMid) {
    const line = el("div", { class: "median-line", style: `--x:${yearX(kidMid, from, to).toFixed(4)}` },
      el("span", { text: `${region.name} 아이들 ${kidMid}년` }));
    box.append(line);
  }
  const axis = el("div", { class: "ytrack" });
  for (let y = 1990; y < to; y += 10) axis.append(el("em", { style: `left:${(yearX(y, from, to) * 100).toFixed(2)}%`, text: `${y}` }));
  box.append(el("div", { class: "yaxis" }, el("div"), axis));
  $("yearsSub").textContent = `눈금 하나가 책 한 권, 점은 가운데값입니다. 같은 질문(${age.questions.map((q) => `"${q.text}"`).join(", ")})에도 AI마다 권한 책이 나온 해가 다릅니다. 측정 주 ${state.data.meta.week}.`;
  const types = state.data.meta.citation_types;
  const src = state.data.models.map((m) => {
    const best = Object.entries(age.sources[m.id] || {}).sort((a, b) => b[1] - a[1])[0];
    return best ? `${modelLabel(m.id)} ${types[best[0]] || best[0]}` : null;
  }).filter(Boolean);
  $("sourcesLine").textContent = src.length ? `AI가 근거로 가장 많이 연 곳: ${src.join(" · ")}` : "";
  $("yearsSection").hidden = false;
}

function renderLoanList(age, region) {
  const list = $("loanList");
  list.replaceChildren();
  $("loanTitle").textContent = `${region.name} ${age.label} 아이들이 많이 빌린 책`;
  const [s, e] = state.data.meta.loan_period;
  $("loanSub").textContent = `${s} ~ ${e} 공공도서관 대출 건수 순. 같은 시리즈는 한 줄로 묶음.`;
  const warn = $("smallWarn");
  warn.hidden = !region.small_sample;
  warn.textContent = region.small_sample
    ? `${region.name}은 이 기간 대출 기록이 적어(1위 ${region.top1_loans}건) 순위가 쉽게 바뀝니다. 전국 순위도 함께 보세요.` : "";
  if (!region.loans.length) {
    list.append(el("li", { class: "sub", text: "이 지역·나이의 대출 기록이 없습니다." }));
    return;
  }
  for (const b of region.loans) {
    const meta = el("div", { class: "m",
      text: `대출 ${num(b.loans)}건${b.volumes > 1 ? ` (시리즈 ${b.volumes}권 합)` : ""}${b.year ? ` · ${b.year}년` : ""}` });
    const who = el("div", { class: b.ai.length ? "who-ai" : "who-ai none",
      text: b.ai.length ? `AI ${b.ai.length}곳 · ${b.ai.map(modelLabel).join(", ")}` : "AI 0곳" });
    list.append(el("li", { class: "book" }, el("span", { class: "callno", text: b.rank }), cover(b.image, b.name, "thumb"),
      el("div", {}, bookLink(b.name, b.url), meta, who)));
  }
}

function renderAiList(age, region) {
  const list = $("aiList");
  list.replaceChildren();
  const top = state.data.meta.top_n;
  const sorted = [...age.ai_books].sort((a, b) =>
    aiModelsOf(b).length - aiModelsOf(a).length || (region.ai_rank[a.key] || 1e9) - (region.ai_rank[b.key] || 1e9));
  $("aiSub").textContent = `여러 AI가 함께 꼽은 책부터 놓았습니다. 초록 글씨는 우리 지역 또래 대출 ${top}위 안입니다.`;
  sorted.slice(0, state.aiShown).forEach((b, i) => {
    const models = aiModelsOf(b);
    const rank = region.ai_rank[b.key];
    const where = el("div", { class: "who-ai" });
    if (rank) where.append(el("span", { class: rank <= top ? "lib" : "", text: `${region.name} 대출 ${rank}위` }));
    else where.append(`${region.name} 대출 상위 ${region.groups}종 밖`);
    where.append(` · AI ${models.length}곳: ${models.map(modelLabel).join(", ")}`);
    const seen = Math.max(...b.by.map((x) => x.mentions4w || 0));
    const trials = Math.max(...b.by.map((x) => x.trials4w || 0));
    const parts = [];
    if (b.first_year) parts.push(`${b.first_year}년`);
    if (b.total_loans) parts.push(`정보나루 누적 대출 ${num(b.total_loans)}회`);
    if (trials) parts.push(`지난 ${trials}번 측정 중 ${seen}번 등장`);
    if (b.found === false) parts.push("도서관 목록에서 같은 제목을 찾지 못함");
    list.append(el("li", { class: "book" }, el("span", { class: "rk", text: i + 1 }), cover(b.image, b.name, "thumb"),
      el("div", {}, bookLink(b.name, b.url), el("div", { class: "m", text: parts.join(" · ") }), where)));
  });
  const more = $("moreAi");
  more.hidden = sorted.length <= state.aiShown;
  more.textContent = `더 보기 (${sorted.length - state.aiShown}권 남음)`;
}

function renderFoot() {
  const m = state.data.meta;
  $("footMeta").textContent = `AI 답 측정 주: ${m.week} 주 (GenRank 측정 방법 ${m.methodology}) · 대출 기간: ${m.loan_period[0]} ~ ${m.loan_period[1]} · 자료 갱신: ${m.built}`;
  $("repoLink").href = REPO_URL;
}

function update() {
  const age = currentAge();
  const region = age.regions[state.region] || age.regions.all;
  renderControls();
  renderFinding(age, region);
  renderHeadline(age, region);
  renderYears(age, region);
  renderLoanList(age, region);
  renderAiList(age, region);
  $("lists").hidden = false;
  $("shareSection").hidden = false;
  const url = new URL(location.href);
  url.searchParams.set("age", state.age);
  url.searchParams.set("region", state.region);
  history.replaceState(null, "", url);
}

async function share() {
  const age = currentAge();
  const region = age.regions[state.region];
  const text = `AI가 권한 책 vs ${region.name} ${age.label} 아이들이 실제로 빌린 책`;
  try {
    if (navigator.share) await navigator.share({ title: document.title, text, url: location.href });
    else { await navigator.clipboard.writeText(`${text}\n${location.href}`); $("shareMsg").textContent = "주소를 복사했습니다."; }
  } catch (e) {
    if (e.name !== "AbortError") $("shareMsg").textContent = "보내기에 실패했습니다. 주소창의 주소를 복사해 주세요.";
  }
}

async function start() {
  const status = $("status");
  const slow = setTimeout(() => { status.textContent = "응답이 늦어지고 있습니다. 조금만 기다려 주세요…"; }, SLOW_MS);
  try {
    const res = await fetch(DATA_URL, { cache: "no-cache" });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    state.data = await res.json();
    if (!state.data.ages || !state.data.ages.length) throw new Error("빈 자료");
  } catch (e) {
    clearTimeout(slow);
    status.textContent = `자료를 불러오지 못했습니다(${e.message}). 잠시 뒤 새로고침해 주세요.`;
    status.classList.add("error");
    return;
  }
  clearTimeout(slow);
  status.hidden = true;
  const params = new URLSearchParams(location.search);
  if (state.data.ages.some((a) => a.id === params.get("age"))) state.age = params.get("age");
  if (params.get("region") && currentAge().regions[params.get("region")]) state.region = params.get("region");
  $("moreAi").addEventListener("click", () => { state.aiShown += AI_LIST_STEP; renderAiList(currentAge(), currentAge().regions[state.region]); });
  $("shareBtn").addEventListener("click", share);
  renderFoot();
  update();
}

start();
