// "Tomorrow's index": one guess per US session, and a tree by the lake that grows a little every day someone comes by.
// The state of a nickname is one small object, kept on the visitor's device and as a retained message on the public relays:
//   n name · p planted on · w drops of water · ld last watering day (KST) · gd base of the last guess that brought water · fl blossoms (= right guesses)
//   md last meditation day · mc meditation stamps · hd last day a neighbour's tree was watered
//   tot guesses judged · st streak · bs best streak · g { b: last close known when guessing, d: 1 up / -1 down } · u last change
export const GROVE = new Map();            // nickname hash -> state, everyone's
const DAY = /^20\d\d-\d\d-\d\d$/, int = (v, hi) => Number.isInteger(v) && v >= 0 && v <= hi;
export const valid = m => !!m && typeof m === 'object' && typeof m.n === 'string' && m.n.length > 0 && m.n.length <= 24 && DAY.test(m.p) && int(m.w, 9999) && (m.ld === '' || DAY.test(m.ld)) && (m.gd === '' || DAY.test(m.gd))
  && int(m.tot, 9999) && int(m.fl, m.tot) && int(m.bs, m.fl) && int(m.st, m.bs) && (m.g === null || (!!m.g && DAY.test(m.g.b) && (m.g.d === 1 || m.g.d === -1))) && (m.md === undefined || m.md === '' || DAY.test(m.md)) && (m.hd === undefined || m.hd === '' || DAY.test(m.hd)) && (m.mc === undefined || int(m.mc, 9999)) && Number.isFinite(m.u) && m.u > 0;
export const blank = (n, today) => ({ n, p: today, w: 0, ld: '', gd: '', fl: 0, tot: 0, st: 0, bs: 0, g: null, md: '', mc: 0, hd: '', u: 1 });
export const full = s => ({ md: '', mc: 0, hd: '', ...s });   // states saved before stamps and shared watering existed
// the copy that has lived longer wins; between equals, the later change
export const better = (a, b) => !b || (a.tot !== b.tot ? a.tot > b.tot : a.w !== b.w ? a.w > b.w : a.u > b.u);

// US market holidays, so the board can name the session it asks about
const HOL = new Set(['2026-12-25', '2027-01-01', '2027-01-18', '2027-02-15', '2027-03-26', '2027-05-31', '2027-06-18', '2027-07-05', '2027-09-06', '2027-11-25', '2027-12-24']);
export function nextSession(d){ const t = new Date(d + 'T12:00:00Z'); do t.setUTCDate(t.getUTCDate() + 1); while ([0, 6].includes(t.getUTCDay()) || HOL.has(t.toISOString().slice(0, 10))); return t.toISOString().slice(0, 10); }
const NYF = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' });
function ny(now){ const p = Object.fromEntries(NYF.formatToParts(now).map(x => [x.type, x.value])); return { d: `${p.year}-${p.month}-${p.day}`, m: +p.hour*60 + +p.minute }; }
export const target = sp => nextSession(sp[sp.length-1][0]);
// guesses close when that session opens (09:30 in New York)
export function isOpen(sp, now = new Date()){ const t = target(sp), q = ny(now); return q.d < t || (q.d === t && q.m < 570); }
export function cutoff(t){ const utc = new Date(t + 'T14:30:00Z'), late = ny(utc).m === 570; return late ? '밤 11시 30분' : '밤 10시 30분'; }   // New York 09:30 on the Korean clock

// settle a guess once a later close is known: null, or { hit, from, to, date, d }
export function judge(s, sp){
  if (!s.g) return null; const i = sp.findIndex(q => q[0] === s.g.b), nx = sp[i+1];
  if (i < 0){ if (s.g.b < sp[0][0]){ s.g = null; return null; } return null; } if (!nx) return null;
  const from = sp[i][1], to = nx[1], d = s.g.d, hit = to === from || (to > from) === (d > 0);
  s.tot++; if (hit){ s.fl++; s.st++; s.bs = Math.max(s.bs, s.st); } else s.st = 0; s.g = null; s.u = Date.now(); return { hit, from, to, date: nx[0], d };
}
export function guess(s, sp, d){ if (!isOpen(sp)) return false; const b = sp[sp.length-1][0]; if (s.g && s.g.b !== b) return false; s.g = { b, d }; const drop = s.gd !== b; if (drop){ s.gd = b; s.w++; } s.u = Date.now(); return drop ? 'drop' : 'changed'; }
export function water(s, today){ if (s.ld === today) return false; s.ld = today; s.w++; s.u = Date.now(); return true; }

export function stamp(s, today){ if (s.md === today) return false; s.md = today; s.mc++; s.u = Date.now(); return true; }
export const lamps = s => Math.min(5, Math.floor((s.mc || 0)/7));
// the tree everyone grows together: every drop anyone ever gave counts (one person at most 400)
export const GOALS = [0, 40, 100, 250, 600, 1400, 3000, 6500, 14000];
export function together(){ let w = 0, fl = 0; for (const s of GROVE.values()){ w += Math.min(400, s.w); fl += s.fl; } let lv = 0; while (lv < GOALS.length-1 && w >= GOALS[lv+1]) lv++; return { w, fl, lv, next: GOALS[lv+1] || null }; }
// new-year wishes: a fixed list, so nothing unkind can be written on a lantern
export const WISHES = ['올해는 건강이 먼저예요', '가족과 더 자주 웃기를', '서두르지 않는 한 해', '공부한 만큼 보이는 한 해', '흔들려도 내 원칙대로', '기다림이 열매가 되기를', '두 발 뻗고 잠드는 투자', '새로운 도전에 용기를', '좋은 사람들과 함께하기를', '어스 모두 평안하기를'];
export const WISH = new Map();             // nickname hash -> { n, k, d }
export const validWish = (m, today) => !!m && typeof m.n === 'string' && m.n.length > 0 && m.n.length <= 24 && int(m.k, WISHES.length-1) && DAY.test(m.d) && m.d <= today && (Date.parse(today) - Date.parse(m.d))/864e5 <= 40;

export const STAGES = [[0, '씨앗', '🌰'], [1, '새싹', '🌱'], [4, '묘목', '🌿'], [12, '어린나무', '🪴'], [30, '나무', '🌳'], [70, '큰 나무', '🌳'], [150, '아름드리나무', '🌳']];
export const stageOf = w => { let i = 0; while (i < STAGES.length-1 && w >= STAGES[i+1][0]) i++; return i; };
export function crowd(sp){ const b = sp[sp.length-1][0]; let up = 0, dn = 0; for (const s of GROVE.values()) if (s.g && s.g.b === b) s.g.d > 0 ? up++ : dn++; return { up, dn, n: up + dn, p: up + dn ? Math.round(up/(up+dn)*100) : 50 }; }
export const leaders = () => [...GROVE.values()].filter(s => s.st >= 1).sort((a, b) => b.st - a.st || b.fl - a.fl || a.u - b.u).slice(0, 5);
export const koDate = d => { const t = new Date(d + 'T12:00:00Z'); return `${t.getUTCMonth()+1}월 ${t.getUTCDate()}일(${'일월화수목금토'[t.getUTCDay()]})`; };

export const GROVE_CSS = `
.gv h3{margin:0 0 4px;font:700 18px/1.4 "Gowun Batang",serif;word-break:keep-all}
.gv .sub{margin:0 0 12px;font-size:14px;line-height:1.6;color:var(--ink2);word-break:keep-all}
.gv .res{margin-bottom:14px;padding:11px 14px;border-radius:12px;background:#f3e3b4;color:#4a3a10;font-size:15px;line-height:1.55;word-break:keep-all}
.gv .pick{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.gv .pick button{min-height:74px;border:2px solid var(--line);border-radius:16px;background:#fffdf5;font:700 21px/1.2 "Gowun Batang",serif}
.gv .pick .u{color:#c0392b}.gv .pick .d{color:#2d5fa8}
.gv .pick button:hover:not(:disabled){background:#f7efd8}
.gv .pick .u.on{background:#c0392b;border-color:#c0392b;color:#fff}.gv .pick .d.on{background:#2d5fa8;border-color:#2d5fa8;color:#fff}
.gv .pick button:disabled{cursor:default}.gv .pick button:disabled:not(.on){opacity:.45}
.gv .crowd{margin-top:12px;font-size:14px;color:var(--ink2);font-variant-numeric:tabular-nums}
.gv .crowd .lb{display:flex;justify-content:space-between;margin-bottom:5px}
.gv .crowd .br{display:flex;height:12px;border-radius:6px;overflow:hidden;background:#2d5fa8}.gv .crowd .br i{display:block;background:#c0392b;transition:width .5s}
.gv .tree{margin-top:20px;padding-top:16px;border-top:1px solid rgba(63,107,53,.2)}
.gv .row{display:flex;align-items:center;gap:14px}.gv .em{font-size:52px;line-height:1;flex:0 0 auto}.gv .gr{flex:1;min-width:0}
.gv .bar2{height:10px;border-radius:5px;background:#e3e6cb;overflow:hidden;margin:8px 0 6px}.gv .bar2 i{display:block;height:100%;background:#5d8a3a;transition:width .5s}
.gv .sm{font-size:13.5px;line-height:1.5;color:var(--ink2);word-break:keep-all}
.gv .wt{width:100%;margin-top:12px;min-height:52px;border:0;border-radius:14px;background:var(--ink);color:#fbf6e6;font:700 17px/1 "Gowun Batang",serif}.gv .wt:disabled{background:#c9cfb6;color:#55604a;cursor:default}
.gv .lead{margin-top:20px;padding-top:16px;border-top:1px solid rgba(63,107,53,.2)}
.gv ol{margin:6px 0 0;padding:0;list-style:none}.gv li{display:flex;gap:10px;padding:8px 2px;border-bottom:1px solid rgba(63,107,53,.13);font-size:15px}.gv li:last-child{border:0}.gv li b{flex:0 0 20px;color:#8a6414}.gv li span{flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.gv .nb{display:flex;align-items:center;gap:10px;padding:7px 2px;border-bottom:1px solid rgba(63,107,53,.13);font-size:15px}.gv .nb:last-child{border:0}.gv .nb span{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.gv .nb button{min-height:40px;padding:0 14px;border:1.5px solid var(--line);border-radius:11px;background:#fffdf5;font-size:14px;white-space:nowrap}.gv .nb button:disabled{opacity:.5;cursor:default}
.gv .st{display:flex;gap:7px;margin:10px 0 8px}.gv .st i{flex:0 1 38px;aspect-ratio:1;border-radius:50%;border:2px dashed rgba(63,107,53,.35);display:grid;place-items:center;font-style:normal;font-size:18px}.gv .st i.on{border:2px solid #b8913a;background:#f6e3ae}
.gv .ws{display:grid;grid-template-columns:1fr 1fr;gap:8px}.gv .ws button{min-height:52px;padding:8px 12px;border:1.5px solid var(--line);border-radius:13px;background:#fffdf5;font-size:15px;line-height:1.4;word-break:keep-all}.gv .ws button.on{background:#f6e3ae;border-color:#b8913a;font-weight:700}
@media(max-width:480px){.gv .ws{grid-template-columns:1fr}}
`;
const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x !== undefined) e.textContent = x; return e; };
const num2 = v => v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
export const resultLine = r => `${koDate(r.date)} S&P 500은 ${num2(r.to)}(${r.to >= r.from ? '+' : ''}${((r.to/r.from-1)*100).toFixed(2)}%)로 마감했어요.`;

// api: { state(), sp(), today(), last(), pick(d), water(), help(id), neighbours(), me(), wish(k) }
const shell = (body, api, draw) => { const root = el('div', 'gv'); body.append(root); const go = () => { root.replaceChildren(); const s = api.state(); if (!s) root.append(el('div', 'msg', '닉네임으로 들어온 뒤에 이용할 수 있어요.')); else draw(root, s, go); }; go(); return go; };
const meter = k => { const b = el('div', 'bar2'), i = el('i'); i.style.width = Math.round(k*100) + '%'; b.append(i); return b; };

export function treeView(body, api){
  shell(body, api, (root, s, go) => {
    const g = stageOf(s.w), nx = STAGES[g+1], row = el('div', 'row'), gr = el('div', 'gr'), today = api.today();
    gr.append(el('h3', '', `${s.n}님의 ${STAGES[g][1]}`), meter(nx ? (s.w - STAGES[g][0])/(nx[0] - STAGES[g][0]) : 1), el('div', 'sm', (nx ? `물 ${s.w}번 · ${nx[1]}까지 ${nx[0]-s.w}번 남았어요` : `물 ${s.w}번 · 끝까지 자란 나무예요`) + ` · 꽃 ${s.fl}송이`)); row.append(el('div', 'em', STAGES[g][2]), gr); root.append(row);
    const done = s.ld === today, w = el('button', 'wt', done ? '오늘은 물을 줬어요' : '💧 오늘의 물 주기'); w.type = 'button'; w.disabled = done; w.addEventListener('click', () => { api.water(); go(); }); root.append(w);
    const p = el('p', 'sub', '같은 닉네임으로 들어오면 나무가 이어져요. 며칠 못 와도 시들지 않고 기다려요.'); p.style.margin = '10px 0 0'; root.append(p);
    const nb = el('div', 'lead'), L = api.neighbours(), gave = s.hd === today; nb.append(el('h3', '', '이웃 나무에 물 주기'), el('div', 'sm', gave ? '오늘은 이웃에게 물을 나눠 줬어요. 내일 또 나눌 수 있어요.' : '하루 한 번 이웃 나무에 물을 나눠 주세요. 이웃이 다시 오면 알려 주고, 내 나무도 한 모금 마셔요.'));
    for (const [id, q] of L){ const d = el('div', 'nb'), b = el('button', '', '💧 물 주기'); b.type = 'button'; b.disabled = gave; b.addEventListener('click', () => { api.help(id); go(); }); d.append(el('b', '', STAGES[stageOf(q.w)][2]), el('span', '', `${q.n}님의 ${STAGES[stageOf(q.w)][1]}`), b); nb.append(d); }
    if (!L.length) nb.append(el('div', 'sm', '아직 이웃 나무가 없어요.')); root.append(nb);
    const sd = el('div', 'lead'), st = el('div', 'st'), on = s.mc % 7 || (s.mc && s.md === today ? 7 : 0); for (let i = 0; i < 7; i++) st.append(el('i', i < on ? 'on' : '', i < on ? '🧘' : '')); sd.append(el('h3', '', '명상 도장'), st, el('div', 'sm', (s.md === today ? '오늘 도장을 찍었어요.' : '하루 1분 명상하면 도장을 찍어 드려요.') + ` 일곱 개를 모을 때마다 나무에 등불이 걸려요. 지금 등불 ${lamps(s)}개`)); root.append(sd);
    const bg = el('div', 'lead'), t = together(); bg.append(el('h3', '', '함께 키우는 나무'), meter(t.next ? (t.w - GOALS[t.lv])/(t.next - GOALS[t.lv]) : 1), el('div', 'sm', t.next ? `모두가 준 물 ${t.w.toLocaleString()}번 · ${(t.next - t.w).toLocaleString()}번 더 모이면 나무가 자라고 꽃비가 내려요` : `모두가 준 물 ${t.w.toLocaleString()}번 · 끝까지 자랐어요`)); root.append(bg);
  });
}
export function guessView(body, api){
  const go = shell(body, api, (root, s, go) => {
    const sp = api.sp(), [bd, bv] = sp[sp.length-1], t = target(sp), open = isOpen(sp), mine = s.g && s.g.b === bd ? s.g.d : 0, r = api.last();
    if (r) root.append(el('div', 'res', `${r.hit ? '🌸 맞혔어요!' : '🍃 이번에는 빗나갔어요.'} ${resultLine(r)}${r.hit ? ' 나무에 꽃이 한 송이 피었어요.' : ' 나무는 그대로 잘 자라고 있어요.'}`));
    root.append(el('h3', '', `${koDate(t)} 미국장, S&P 500은 오를까요?`), el('p', 'sub', `기준은 ${koDate(bd)} 종가 ${num2(bv)}이에요. ` + (open ? `${koDate(t)} ${cutoff(t)}(한국 시간)까지 고를 수 있고, 다음 날 아침 7시쯤 결과가 나와요.` : '지금은 마감됐어요. 결과는 아침 7시쯤 나와요.')));
    const pk = el('div', 'pick'); for (const [d, c, tx] of [[1, 'u', '▲ 오른다'], [-1, 'd', '▼ 내린다']]){ const b = el('button', c + (mine === d ? ' on' : ''), tx); b.type = 'button'; b.disabled = !open; b.setAttribute('aria-pressed', mine === d); b.addEventListener('click', () => { if (mine !== d){ api.pick(d); go(); } }); pk.append(b); } root.append(pk);
    const cr = el('div', 'crowd'), k = crowd(sp);
    if (mine || !open){ if (k.n){ const lb = el('div', 'lb'), br = el('div', 'br'), i = el('i'); i.style.width = k.p + '%'; br.append(i); lb.append(el('span', '', `오른다 ${k.p}% (${k.up}명)`), el('span', '', `내린다 ${100-k.p}% (${k.dn}명)`)); cr.append(lb, br); } else cr.textContent = '이번에는 고른 분이 아직 없어요.'; }
    else cr.textContent = '고르면 나무에 물이 한 번 더 가고, 다른 어스들의 선택도 볼 수 있어요.';
    root.append(cr);
    const ld = el('div', 'lead'), L = leaders(); ld.append(el('h3', '', '연속 적중 순위'));
    if (s.tot) ld.append(el('div', 'sm', `내 기록 ${s.tot}번 중 ${s.fl}번 적중 · 지금 ${s.st}연속 · 최고 ${s.bs}연속`));
    if (L.length){ const ol = el('ol'); L.forEach((q, i) => { const li = el('li'); li.append(el('b', '', String(i+1)), el('span', '', q.n), el('em', '', `${q.st}연속`)); li.lastChild.style.fontStyle = 'normal'; ol.append(li); }); ld.append(ol); } else ld.append(el('div', 'sm', '첫 번째 이름을 남겨 보세요.'));
    root.append(ld, el('div', 'foot', '재미로 하는 맞히기예요. 투자 권유가 아니고 상품도 없어요. 닉네임과 선택은 다른 방문객에게 보여요.'));
  });
  const iv = setInterval(go, 15000); return () => clearInterval(iv);
}
export function wishView(body, api){
  shell(body, api, (root, s, go) => {
    const mine = WISH.get(api.me()); root.append(el('h3', '', '새해 소원등 띄우기'), el('p', 'sub', mine ? '내 등이 호수 위에 떠 있어요. 다른 문구를 고르면 새 등으로 바뀌어요.' : '마음에 드는 문구를 고르면 등이 호수 위로 떠올라요.'));
    const g = el('div', 'ws'); WISHES.forEach((t, k) => { const b = el('button', mine && mine.k === k ? 'on' : '', t); b.type = 'button'; b.addEventListener('click', () => api.wish(k)); g.append(b); }); root.append(g, el('div', 'foot', `지금 호수 위에 소원등 ${WISH.size}개가 떠 있어요 · 등에는 닉네임이 함께 보이고 40일 뒤에 사라져요.`));
  });
}
