// The day's market: a map of the S&P 500 (area = company value, colour = the day's change) and highlights with daily candles. Data: map.json, made once a day after the US close.
export const MAP = { d: null, at: 0 };
export async function loadMap(){
  if (MAP.d && Date.now() - MAP.at < 600000) return true;
  for (const url of ['https://raw.githubusercontent.com/kwei958/mirror-lake/main/map.json', 'map.json']){
    try { const r = await fetch(url, { cache: 'no-store' }); if (!r.ok) continue; const d = await r.json();
      if (!Array.isArray(d.m) || d.m.length < 100 || !Array.isArray(d.h) || !Array.isArray(d.sectors) || !d.m.every(x => typeof x[0] === 'string' && x[3] > 0 && Number.isFinite(x[4]) && d.sectors[x[2]])) continue;
      MAP.d = d; MAP.at = Date.now(); return true; } catch(e){}
  }
  return !!MAP.d;
}
export const MARKET_CSS = `
.mk .hd{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 14px;margin-bottom:10px;font-size:14.5px;line-height:1.5;word-break:keep-all}
.mk .hd b{font:700 17px/1.4 "Gowun Batang",serif}
.mk .hd span{font-variant-numeric:tabular-nums}
.mk canvas{display:block;width:100%;border-radius:8px;touch-action:pan-y}
.mk .lg{display:flex;align-items:center;gap:8px;margin-top:10px;font-size:12.5px;color:var(--ink2);font-variant-numeric:tabular-nums}
.mk .lg i{flex:0 1 180px;height:10px;border-radius:5px}
.mk .tip{min-height:46px;margin-bottom:8px;padding:8px 12px;border-radius:10px;background:#f1ead0;font-size:14.5px;line-height:1.5;display:flex;flex-wrap:wrap;gap:0 12px;align-items:center;word-break:keep-all}
.mk h3{margin:22px 0 8px;font:700 17px/1.4 "Gowun Batang",serif}.mk h3:first-of-type{margin-top:6px}
.mk .cards{display:grid;grid-template-columns:repeat(2,1fr);gap:10px}
.mk .card{min-width:0;border:1px solid rgba(63,107,53,.2);border-radius:12px;background:#fffdf5;padding:10px 12px}
.mk .card .l1{display:flex;justify-content:space-between;gap:8px;font-size:15px;font-variant-numeric:tabular-nums}.mk .card .l1 b{white-space:nowrap}
.mk .card .l2{display:flex;justify-content:space-between;gap:8px;margin:1px 0 6px;font-size:12.5px;color:var(--ink2);font-variant-numeric:tabular-nums}.mk .card .l2 span:first-child{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.mk .card .l2 span:last-child{white-space:nowrap}
.mk .card p{margin:7px 0 0;font-size:12.5px;line-height:1.5;color:var(--ink2);word-break:keep-all}
.mk .sec{display:grid;grid-template-columns:auto 1fr auto;gap:7px 10px;align-items:center;font-size:14px;font-variant-numeric:tabular-nums}
.mk .sec u{position:relative;height:14px;text-decoration:none;background:linear-gradient(90deg,transparent calc(50% - .5px),rgba(63,107,53,.35) calc(50% - .5px),rgba(63,107,53,.35) calc(50% + .5px),transparent calc(50% + .5px))}.mk .sec u i{position:absolute;top:0;bottom:0;border-radius:3px}.mk .sec em{font-style:normal;text-align:right}
@media(max-width:640px){.mk .cards{gap:8px}.mk .card{padding:9px}.mk .card.ix{grid-column:1/-1}}
`;
const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x !== undefined) e.textContent = x; return e; };
const pct = (v, n = 2) => (v > 0 ? '+' : '') + v.toFixed(n) + '%', cls = v => v > 0 ? 'up' : v < 0 ? 'dn_' : '';
const money = b => b >= 1000 ? `$${(b/1000).toFixed(2)}조` : `$${Math.round(b*10).toLocaleString('en-US')}억`;
const kd = d => `${+d.slice(5,7)}월 ${+d.slice(8)}일`;
// the lake's own colours: paper for flat, red for up, blue for down, full strength at 3%
const MID = [221,212,184], UP = [184,50,40], DN = [38,84,150];
export function tint(c){ const k = Math.min(1, Math.abs(c)/3)**.8, T = c >= 0 ? UP : DN; return MID.map((m, i) => Math.round(m + (T[i]-m)*k)); }
const rgb = a => `rgb(${a.join()})`, inkOn = a => (a[0]*.299 + a[1]*.587 + a[2]*.114) > 150 ? '#33301f' : '#fffaf0';

// squarified treemap: items { v } sorted large to small, laid into x,y,w,h
export function squarify(items, x, y, w, h){
  const out = []; let tot = items.reduce((a, q) => a + q.v, 0), i = 0;
  while (i < items.length && w > 0 && h > 0){
    const side = Math.min(w, h), k = w*h/tot; let row = [], sum = 0, best = Infinity;
    while (i < items.length){ const v = items[i].v*k, s = sum + v, hi = Math.max(row.length ? row[0].v*k : v, v), worst = Math.max(side*side*hi/(s*s), s*s/(side*side*v)); if (row.length && worst > best) break; best = worst; row.push(items[i++]); sum = s; }
    const t = sum/side; let p = 0; for (const q of row){ const l = q.v*k/t; out.push(w >= h ? { q, x, y: y+p, w: t, h: l } : { q, x: x+p, y, w: l, h: t }); p += l; tot -= q.v; }
    if (w >= h){ x += t; w -= t; } else { y += t; h -= t; }
  }
  return out;
}
export function drawMap(c, W, H, u = 1, pick = null){
  const d = MAP.d; c.fillStyle = '#4a4a34'; c.fillRect(0, 0, W, H); if (!d) return [];
  const S = d.sectors.map((n, i) => { const L = d.m.filter(x => x[2] === i).map(x => ({ v: x[3], x })).sort((a, b) => b.v - a.v); return { n, L, v: L.reduce((a, q) => a + q.v, 0) }; }).sort((a, b) => b.v - a.v), hit = [];
  c.textBaseline = 'middle';
  for (const s of squarify(S, 0, 0, W, H)){
    const hd = s.h > 46*u && s.w > 44*u ? 17*u : 0; c.save(); c.beginPath(); c.rect(s.x, s.y, s.w, s.h); c.clip();
    if (hd){ c.fillStyle = '#fbf4de'; c.font = `700 ${11.5*u}px "Gowun Dodum",sans-serif`; c.textAlign = 'left'; const chg = s.q.L.reduce((a, q) => a + q.v*q.x[4], 0)/s.q.v, t = s.q.n + ' ' + pct(chg); c.fillText(c.measureText(t).width < s.w - 8*u ? t : s.q.n, s.x + 5*u, s.y + hd/2 + u); }
    for (const b of squarify(s.q.L, s.x + u, s.y + hd, s.w - 2*u, s.h - hd - u)){
      const x = b.q.x, col = tint(x[4]); c.fillStyle = rgb(col); c.fillRect(b.x + .5*u, b.y + .5*u, Math.max(.5, b.w - u), Math.max(.5, b.h - u)); hit.push({ x: b.x, y: b.y, w: b.w, h: b.h, m: x });
      const fs = Math.min(b.w/(x[0].length*.72 + .5), b.h*.42, 34*u); if (fs < 7.5*u) continue; const two = b.h > fs*2.25 && b.w > fs*.62*5.2*.72; c.fillStyle = inkOn(col); c.textAlign = 'center';
      c.font = `700 ${fs}px "Gowun Dodum",system-ui,sans-serif`; c.fillText(x[0], b.x + b.w/2, b.y + b.h/2 - (two ? fs*.42 : 0)); if (two){ c.font = `${fs*.66}px "Gowun Dodum",system-ui,sans-serif`; c.fillText(pct(x[4]), b.x + b.w/2, b.y + b.h/2 + fs*.55); }
    }
    c.restore();
  }
  if (pick){ const b = hit.find(q => q.m[0] === pick); if (b){ c.strokeStyle = '#ffd75e'; c.lineWidth = 3*u; c.strokeRect(b.x + 1.5*u, b.y + 1.5*u, b.w - 3*u, b.h - 3*u); } }
  return hit;
}
const none = body => body.append(el('div', 'msg', '지금은 시장 지도를 불러오지 못했어요. 잠시 뒤에 다시 열어 주세요.'));
const breadth = d => { const up = d.m.filter(x => x[4] > 0).length, dn = d.m.filter(x => x[4] < 0).length; return { up, dn }; };
function head(d){ const h = el('div', 'hd'), b = breadth(d); h.append(el('b', '', `${kd(d.asOf)} 미국장`)); for (const q of d.h.filter(x => x.t === 'ix')){ const s = el('span', '', q.s === '^GSPC' ? 'S&P 500 ' : '나스닥100 '); s.append(el('span', cls(q.c), pct(q.c))); h.append(s); } const s = el('span'); s.append('S&P 500 종목 중 상승 ', el('span', 'up', String(b.up)), ' · 하락 ', el('span', 'dn_', String(b.dn))); h.append(s); return h; }

export function mapView(body){
  const d = MAP.d; if (!d) return none(body); const root = el('div', 'mk'), tip = el('div', 'tip'), cv = el('canvas'), c = cv.getContext('2d'); let hit = [], pick = null, W = 0, H = 0;
  cv.setAttribute('role', 'img'); cv.setAttribute('aria-label', `S&P 500 시장 지도. 네모가 클수록 큰 회사이고, 빨강은 상승, 파랑은 하락이에요.`);
  const say = m => { tip.replaceChildren(); if (!m){ tip.textContent = '네모가 클수록 큰 회사예요. 네모를 누르면 이름과 등락률이 보여요.'; return; } tip.append(el('b', '', m[0]), el('span', '', m[1]), el('span', cls(m[4]), pct(m[4])), el('span', '', d.sectors[m[2]]), el('span', '', '시총 ' + money(m[3]))); };
  const paint = () => { W = cv.clientWidth; if (!W) return; H = Math.round(W < 560 ? Math.min(W*1.45, Math.max(380, innerHeight - 270)) : Math.min(W*.62, Math.max(340, innerHeight - 260))); const r = Math.min(3, devicePixelRatio || 1); cv.style.height = H + 'px'; cv.width = W*r; cv.height = H*r; c.setTransform(r, 0, 0, r, 0, 0); hit = drawMap(c, W, H, 1, pick); };
  const at = e => { const b = cv.getBoundingClientRect(), x = e.clientX - b.left, y = e.clientY - b.top; return hit.find(q => x >= q.x && x < q.x + q.w && y >= q.y && y < q.y + q.h); };
  const show = e => { const q = at(e); if (q && q.m[0] !== pick){ pick = q.m[0]; say(q.m); paint(); } };
  cv.addEventListener('click', show); cv.addEventListener('pointermove', e => { if (e.pointerType === 'mouse') show(e); });
  const lg = el('div', 'lg'), bar = el('i'); bar.style.background = `linear-gradient(90deg,${[-3,-2,-1,0,1,2,3].map(v => rgb(tint(v))).join()})`; lg.append('-3%', bar, '+3%', el('span', '', '파랑 하락 · 빨강 상승'));
  say(null); root.append(head(d), tip, cv, lg, el('div', 'foot', `${kd(d.asOf)} 종가 기준 · 미국장이 끝난 뒤 하루 한 번 새로 그려요 · 시세 Yahoo Finance. 정보 제공용이며 매수·매도 추천이 아니에요.`)); body.append(root);
  paint(); const ro = new ResizeObserver(() => { if (cv.clientWidth !== W) paint(); }); ro.observe(cv); return () => ro.disconnect();
}

// three months of daily candles with the 50-day average
function candles(cv, h){
  const W = cv.clientWidth, H = cv.clientHeight, r = Math.min(3, devicePixelRatio || 1); if (!W) return; cv.width = W*r; cv.height = H*r; const c = cv.getContext('2d'); c.scale(r, r);
  const K = h.k, lo = Math.min(...K.map(k => k[2]), ...h.a.filter(v => v)), hi = Math.max(...K.map(k => k[1]), ...h.a.filter(v => v)), y = v => 5 + (hi - v)/(hi - lo || 1)*(H - 10), s = W/K.length;
  c.strokeStyle = 'rgba(63,107,53,.13)'; c.lineWidth = 1; for (const q of [.25,.5,.75]){ c.beginPath(); c.moveTo(0, Math.round(H*q)+.5); c.lineTo(W, Math.round(H*q)+.5); c.stroke(); }
  c.fillStyle = 'rgba(214,170,70,.22)'; c.fillRect(W - s, 0, s, H);
  K.forEach(([o, u, l, e], i) => { const x = i*s + s/2; c.strokeStyle = c.fillStyle = e >= o ? '#c0392b' : '#2d5fa8'; c.beginPath(); c.moveTo(x, y(u)); c.lineTo(x, y(l)); c.stroke(); const t = y(Math.max(o, e)); c.fillRect(x - s*.36, t, s*.72, Math.max(1, y(Math.min(o, e)) - t)); });
  c.strokeStyle = '#a5761e'; c.lineWidth = 1.5; c.beginPath(); let on = false; h.a.forEach((v, i) => { if (!v) return; const x = i*s + s/2; on ? c.lineTo(x, y(v)) : c.moveTo(x, y(v)); on = true; }); c.stroke();
}
// what the candles say, in facts only
export function note(h){
  const K = h.k, n = K.length, [o, , , c] = K[n-1], pc = K[n-2][3], a = h.a[n-1], pa = h.a[n-2], out = [];
  const hi = Math.max(...K.slice(0, -1).map(k => k[1])), lo = Math.min(...K.slice(0, -1).map(k => k[2]));
  if (K[n-1][1] > hi) out.push('최근 석 달 최고가를 새로 썼어요'); else if (K[n-1][2] < lo) out.push('최근 석 달 최저가를 새로 썼어요');
  if (a && pa) out.push(pc <= pa && c > a ? '50일선 위로 올라섰어요' : pc >= pa && c < a ? '50일선 아래로 내려왔어요' : `50일선보다 ${Math.abs((c/a-1)*100).toFixed(1)}% ${c >= a ? '위' : '아래'}`);
  let run = 1; const up = c > pc; for (let i = n-2; i > 0 && (K[i][3] > K[i-1][3]) === up && K[i][3] !== K[i-1][3]; i--) run++; if (run >= 3 && c !== pc) out.push(`${run}일 연속 ${up ? '상승' : '하락'}`);
  return out.slice(0, 2).join(' · ');
}
export function lightView(body){
  const d = MAP.d; if (!d) return none(body); const root = el('div', 'mk'), all = []; body.append(root); root.append(head(d));
  const cards = (t, L, ix) => { if (!L.length) return; root.append(el('h3', '', t)); const g = el('div', 'cards'); for (const h of L){ const k = el('div', 'card' + (ix ? ' ix' : '')), a = el('div', 'l1'), b = el('div', 'l2'), cv = el('canvas'); cv.style.height = ix ? '130px' : '92px'; cv.setAttribute('role', 'img');
      const nm = ix ? (h.s === '^GSPC' ? 'S&P 500' : '나스닥100') : h.s; a.append(el('b', '', nm), el('b', cls(h.c), pct(h.c))); b.append(el('span', '', ix ? '최근 석 달 일봉' : h.n), el('span', '', (ix ? '' : '$') + h.p.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })));
      const f = note(h); cv.setAttribute('aria-label', `${nm} 일봉 차트. ${f}`); k.append(a, b, cv, el('p', '', (h.t === 'vol' ? `거래량이 평소의 ${h.v}배 · ` : '') + f)); g.append(k); all.push([cv, h]); } root.append(g); };
  const by = t => d.h.filter(h => h.t === t && Array.isArray(h.k) && h.k.length > 5);
  cards('지수 일봉', by('ix'), true);
  root.append(el('h3', '', '업종별 하루 등락')); const sec = el('div', 'sec'), S = d.sectors.map((n, i) => { const L = d.m.filter(x => x[2] === i), v = L.reduce((a, x) => a + x[3], 0); return { n, c: L.reduce((a, x) => a + x[3]*x[4], 0)/v }; }).sort((a, b) => b.c - a.c), mx = Math.max(.5, ...S.map(s => Math.abs(s.c)));
  for (const s of S){ const u = el('u'), i = el('i'), w = Math.abs(s.c)/mx*50; i.style.cssText = `width:${w}%;${s.c >= 0 ? 'left:50%' : `right:50%`};background:${s.c >= 0 ? '#c0392b' : '#2d5fa8'}`; u.append(i); sec.append(el('span', '', s.n), u, el('em', cls(s.c), pct(s.c))); } root.append(sec);
  cards('가장 많이 오른 종목', by('up')); cards('가장 많이 내린 종목', by('dn')); cards('거래가 평소보다 많았던 종목', by('vol'));
  root.append(el('div', 'foot', `S&P 500과 나스닥100 종목 중에서 골랐어요 · 최근 석 달 일봉, 갈색 선은 50일 평균 · 업종 등락은 시가총액으로 가중한 평균 · ${kd(d.asOf)} 종가 기준, 시세 Yahoo Finance. 정보 제공용이며 매수·매도 추천이 아니에요.`));
  const paint = () => all.forEach(([cv, h]) => candles(cv, h)); paint(); let w = root.clientWidth; const ro = new ResizeObserver(() => { if (root.clientWidth !== w){ w = root.clientWidth; paint(); } }); ro.observe(root); return () => ro.disconnect();
}
export const boardLine = () => { const d = MAP.d; if (!d) return null; const b = breadth(d); return { date: kd(d.asOf), ...b }; };
