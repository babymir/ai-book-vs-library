// 대출 카드를 그림 한 장으로 그린다. 도서관에서 인터넷 없이 보거나 메신저로 보내기 위한 것. 표지는 넣지 않는다
"use strict";

const IMAGE = { width: 1080, pad: 72, head: 190, row: 132, foot: 110, dateX: 850, minRows: 5,
  buff: "#f5e6bf", line: "#d9c48d", red: "#a8321f", ink: "#1d1b17", ink2: "#5d4a1c",
  font: '"Pretendard Variable", Pretendard, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif' };

/** 칸보다 긴 글은 줄임표로 자른다. */
function fit(ctx, text, width) {
  if (ctx.measureText(text).width <= width) return text;
  let cut = text;
  while (cut && ctx.measureText(`${cut}…`).width > width) cut = cut.slice(0, -1);
  return `${cut}…`;
}

function cardImage(list) {
  const { width, pad, head, row, foot, dateX } = IMAGE;
  const rows = Math.max(list.items.length, IMAGE.minRows);
  const bottom = head + rows * row;
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = bottom + foot;
  const ctx = canvas.getContext("2d");
  const write = (text, x, y, size, color, weight = 600, align = "left") => {
    ctx.font = `${weight} ${size}px ${IMAGE.font}`;
    ctx.fillStyle = color;
    ctx.textAlign = align;
    ctx.fillText(text, x, y);
  };
  const line = (x1, y1, x2, y2, color, thick = 2) => {
    ctx.strokeStyle = color;
    ctx.lineWidth = thick;
    ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
  };
  ctx.fillStyle = IMAGE.buff;
  ctx.fillRect(0, 0, width, canvas.height);
  write("대출 카드", width / 2, 104, 58, IMAGE.ink, 700, "center");
  line(pad, 134, width - pad, 134, IMAGE.red, 3);
  line(pad, 141, width - pad, 141, IMAGE.red, 3);
  write("책 이름과 분류 번호", pad, 178, 26, IMAGE.ink2);
  write("읽은 날", (dateX + width - pad) / 2, 178, 26, IMAGE.ink2, 600, "center");
  for (let i = 0; i < rows; i += 1) line(pad, head + (i + 1) * row, width - pad, head + (i + 1) * row, IMAGE.line);
  line(dateX, 141, dateX, bottom, IMAGE.red);
  list.items.forEach((book, i) => {
    const y = head + i * row;
    ctx.font = `700 40px ${IMAGE.font}`;
    write(fit(ctx, list.title(book), dateX - pad - 24), pad, y + 58, 40, IMAGE.ink, 700);
    ctx.font = `400 28px ${IMAGE.font}`;
    const info = [book.class_no && `분류 ${book.class_no}`, book.author].filter(Boolean).join(" · ");
    write(fit(ctx, info, dateX - pad - 24), pad, y + 102, 28, IMAGE.ink2, 400);
    if (book.read) write(book.read, (dateX + width - pad) / 2, y + 80, 42, IMAGE.red, 800, "center");
  });
  write("출처: GenRank.com, 도서관 정보나루", pad, bottom + 66, 26, IMAGE.ink2, 400);
  if (list.due) write(`반납일 ${list.dueDay()}`, width - pad, bottom + 66, 32, IMAGE.red, 700, "right");
  return new Promise((done, fail) => canvas.toBlob((blob) => (blob ? done(blob) : fail(new Error("그림 변환 실패"))), "image/png"));
}
