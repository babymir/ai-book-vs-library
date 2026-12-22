// 빌릴 책 쪽지: 고른 책을 이 브라우저에만 저장하고 글로 보낸다
"use strict";

const NOTE_KEY = "ai-book-note";

const note = {
  items: [],
  load() {
    try {
      const saved = JSON.parse(localStorage.getItem(NOTE_KEY) || "[]");
      this.items = Array.isArray(saved) ? saved.filter((b) => b && b.name) : [];
    } catch (e) {
      this.items = []; // 저장 공간을 못 쓰는 브라우저: 이번 화면에서만 담긴다
    }
  },
  save() {
    try { localStorage.setItem(NOTE_KEY, JSON.stringify(this.items)); } catch (e) { /* 저장 못 해도 담기는 된다 */ }
  },
  id(book) { return `${book.name}|${book.vol || ""}|${book.author || ""}`; },
  has(book) { return this.items.some((b) => this.id(b) === this.id(book)); },
  toggle(book) {
    if (this.has(book)) this.items = this.items.filter((b) => this.id(b) !== this.id(book));
    else this.items.push({ name: book.name, vol: book.vol || "", author: book.author || "", class_no: book.class_no || "", url: book.url || "" });
    this.save();
  },
  clear() { this.items = []; this.save(); },
  line(b) { return [`『${b.name}』${b.vol ? ` ${b.vol}권` : ""}`, b.author, b.class_no && `분류 ${b.class_no}`].filter(Boolean).join(" · "); },
  text() {
    return ["도서관에서 빌릴 책", ...this.items.map((b) => `□ ${this.line(b)}`)].join("\n");
  },
};
