// 대출 카드: 고른 책, 반납일, 읽은 날을 이 브라우저에만 저장한다
"use strict";
document.documentElement.classList.add("js"); // 휴대폰에서 대출 카드를 화면 아래 띠로 바꾼다. 스크립트가 없으면 본문 끝의 보통 카드로 남는다

const CARD_KEY = "ai-book-note";
const DUE_KEY = "ai-book-due";
const LOAN_DAYS = 14; // 공공도서관에서 흔한 대출 기간. 도서관마다 달라 날짜를 고칠 수 있다
const DAY_MS = 86400000;
const FIELDS = ["name", "vol", "author", "class_no", "url", "read"];

/** 이 기기의 오늘에서 며칠 뒤의 날짜: '2027-01-11' */
function dateAfter(days) {
  const d = new Date();
  d.setDate(d.getDate() + days);
  return [d.getFullYear(), d.getMonth() + 1, d.getDate()].map((n) => String(n).padStart(2, "0")).join("-");
}

const card = {
  items: [],
  due: "", // 반납일 '2027-01-11'. 빌리지 않았으면 빈 글자
  load() {
    try {
      const saved = JSON.parse(localStorage.getItem(CARD_KEY) || "[]");
      this.items = Array.isArray(saved) ? saved.filter((b) => b && typeof b.name === "string") : [];
      this.setDue(localStorage.getItem(DUE_KEY));
    } catch (e) {
      this.items = []; // 저장 공간을 못 쓰는 브라우저: 이번 화면에서만 적힌다
    }
  },
  save() {
    try { localStorage.setItem(CARD_KEY, JSON.stringify(this.items)); } catch (e) { /* 저장 못 해도 이번 화면에서는 쓸 수 있다 */ }
  },
  setDue(date) {
    this.due = /^\d{4}-\d{2}-\d{2}$/.test(date || "") ? date : "";
    try { localStorage.setItem(DUE_KEY, this.due); } catch (e) { /* 저장 못 해도 이번 화면에서는 쓸 수 있다 */ }
  },
  /** 반납일까지 남은 날. 지났으면 음수. */
  daysLeft() { return Math.round((Date.parse(this.due) - Date.parse(dateAfter(0))) / DAY_MS); },
  dueDay() { const [, m, d] = this.due.split("-").map(Number); return `${m}월 ${d}일`; },
  dueText() {
    const left = this.daysLeft();
    return left > 0 ? `반납까지 ${left}일` : left === 0 ? "오늘이 반납일입니다" : `반납일이 ${-left}일 지났습니다`;
  },
  id: (b) => `${b.name}|${b.vol || ""}|${b.author || ""}`,
  has(book) { return this.items.some((b) => this.id(b) === this.id(book)); },
  toggle(book) {
    if (this.has(book)) this.items = this.items.filter((b) => this.id(b) !== this.id(book));
    else this.items.push(Object.fromEntries(FIELDS.map((k) => [k, book[k] || ""])));
    this.save();
  },
  /** 읽은 날 도장을 찍거나 지운다. */
  stamp(book) {
    const now = new Date();
    const item = this.items.find((b) => this.id(b) === this.id(book));
    item.read = item.read ? "" : `${now.getMonth() + 1}.${now.getDate()}`;
    this.save();
  },
  clear() { this.items = []; this.save(); this.setDue(""); },
  title: (b) => `${b.name}${b.vol ? ` ${b.vol}권` : ""}`,
  text() {
    const line = (b) => [`『${b.name}』${b.vol ? ` ${b.vol}권` : ""}`, b.author, b.class_no && `분류 ${b.class_no}`].filter(Boolean).join(" · ");
    return [this.due ? `도서관에서 빌린 책 (반납일 ${this.dueDay()})` : "도서관에서 빌릴 책", ...this.items.map((b) => `${b.read ? "■" : "□"} ${line(b)}`)].join("\n");
  },
};
