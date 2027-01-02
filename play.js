// The lakeside arcade (minesweeper, solitaire), the headline board, the 52-week-high leaderboard and the guessing board.
import { loadMap, mapView, lightView, MARKET_CSS } from './market.js?v=1';
import { treeView, guessView, wishView, GROVE_CSS } from './grove.js?v=2';
const CSS = `
#panel{position:fixed;inset:0;z-index:28;display:none;align-items:center;justify-content:center;background:rgba(52,46,18,.42);padding:12px}
#panel.show{display:flex}
#panel .box{width:min(800px,100%);max-height:100%;display:flex;flex-direction:column;background:#fcf7e8;color:var(--ink);border:1px solid var(--line);border-radius:18px;box-shadow:0 18px 60px rgba(50,40,10,.35);overflow:hidden}
#panel .top{display:flex;align-items:center;gap:10px;padding:12px 12px 10px 18px;border-bottom:1px solid rgba(63,107,53,.2)}
#panel .top h2{margin:0;font:700 20px/1.3 "Gowun Batang",serif;white-space:nowrap}
#panel .top .tabs{display:flex;gap:4px;margin-left:6px}
#panel .top .x{margin-left:auto;width:40px;height:40px;border:0;border-radius:12px;background:transparent;font-size:20px}
#panel .top .x:hover{background:rgba(63,107,53,.1)}
#panel button{touch-action:manipulation}
#panel button:focus-visible,#panel a:focus-visible{outline:2px solid var(--gold);outline-offset:2px}
.pt{border:1px solid transparent;background:transparent;padding:8px 13px;border-radius:10px;font-size:14px;white-space:nowrap;min-height:38px}
.pt:hover{background:rgba(63,107,53,.08)}
.pt.on{background:var(--ink);color:#fbf6e6}
.pb{border:1px solid var(--line);background:#fffdf5;border-radius:10px;padding:7px 12px;font-size:14px;min-height:38px;white-space:nowrap}
.pb:hover{background:#f3ecd4}.pb:disabled{opacity:.4;cursor:default}
.pb.on{background:#f0dca4;border-color:#b8913a}
#panel .body{overflow:auto;padding:14px 18px 18px;overscroll-behavior:contain}
#panel .bar{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-bottom:12px}
#panel .bar .sp{flex:1}
#panel .stat{font-size:14px;color:var(--ink2);font-variant-numeric:tabular-nums;white-space:nowrap}
#panel .stat b{font-weight:700;color:var(--ink);font-size:16px}
#panel .msg{min-height:24px;margin-top:12px;font-size:14.5px;line-height:1.6;text-align:center;color:var(--ink2);word-break:keep-all}
#panel .msg.win{color:#7a5410;font-weight:700}
#panel .foot{margin-top:14px;font-size:12.5px;line-height:1.6;color:var(--ink2);word-break:keep-all}

.ms-wrap{overflow:auto;text-align:center}
.ms{display:inline-grid;gap:1px;background:#a9b48d;border:3px solid #7f9168;border-radius:8px;user-select:none;-webkit-user-select:none;-webkit-touch-callout:none}
.ms i{display:flex;align-items:center;justify-content:center;font:700 calc(var(--c)*.56)/1 system-ui,sans-serif;width:var(--c);height:var(--c);background:#d3dfb4;cursor:pointer}
.ms i:nth-child(odd){background:#dae5be}
@media(hover:hover){.ms i:not(.o):hover{background:#eef4d6}}
.ms i.o{background:#fbf5e2;cursor:default}
.ms i.b{background:#dc7a62}
.ms i.w{background:#efc3b5}
.n1{color:#2d5fa8}.n2{color:#33742f}.n3{color:#c0392b}.n4{color:#4a3488}.n5{color:#8a3a1c}.n6{color:#1d7277}.n7{color:#2b2b2b}.n8{color:#77715c}

.sol{position:relative;background:#456b49;border-radius:12px;overflow:hidden;touch-action:none;user-select:none;-webkit-user-select:none}
.sol .slot{position:absolute;border:1.5px solid rgba(255,250,225,.3);border-radius:7px;display:flex;align-items:center;justify-content:center;color:rgba(255,250,225,.38);font:400 28px/1 Georgia,serif}
.sol .slot.stock{cursor:pointer}
.sol .cd{position:absolute;left:0;top:0;border-radius:7px;background:#fffdf4;box-shadow:0 1px 3px rgba(20,30,10,.45);transition:transform .17s ease-out;color:#26301f;cursor:grab;font-family:Georgia,"Times New Roman",serif}
.sol .cd.red{color:#b9342a}
.sol .cd.dn{background:#b8913a;border:3px solid #fffdf4;cursor:default}
.sol .cd.dn>*{display:none}
.sol .cd.dn::after{content:"W";position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font:700 calc(var(--w)*.36)/1 "Gowun Batang",serif;color:#f5e3ae}
.sol .cd.drag{transition:none;cursor:grabbing;box-shadow:0 8px 18px rgba(20,30,10,.45)}
.sol .hint{animation:hintg .62s ease 3}
@keyframes hintg{50%{box-shadow:0 0 0 4px #ffd75e,0 0 20px 6px rgba(255,215,94,.8)}}
.casc{position:absolute;inset:0;width:100%;height:100%;z-index:5;transition:opacity .6s;cursor:pointer}
.sol .cd .a{position:absolute;left:7%;top:4%;font-weight:700;font-size:calc(var(--w)*.31);line-height:1;letter-spacing:-.04em;white-space:nowrap}
.sol .cd .a span{font-size:.85em;margin-left:.08em}
.sol .cd .m{position:absolute;right:8%;bottom:5%;font-size:calc(var(--w)*.62);line-height:1}

.nw{list-style:none;margin:0;padding:0}
.nw li{display:flex;gap:14px;align-items:baseline;padding:13px 4px;border-bottom:1px solid rgba(63,107,53,.16);font-size:16px;line-height:1.5;word-break:keep-all}
.nw li:last-child{border:0}
.nw .by{margin-left:8px;font-size:12.5px;color:var(--ink2);white-space:nowrap}
.nw time{flex:0 0 62px;font-size:12.5px;color:var(--ink2);white-space:nowrap}
.cond{display:flex;flex-direction:column;gap:3px;margin-bottom:12px;padding:12px 14px;border-radius:12px;background:#f3e3b4;color:#4a3a10;line-height:1.5;word-break:keep-all}
.cond b{font-size:17px}.cond span{font-size:14px}
.hi{width:100%;border-collapse:collapse;font-size:14.5px;font-variant-numeric:tabular-nums}
.hi th{font-weight:400;font-size:12.5px;color:var(--ink2);text-align:right;padding:4px 6px 8px;border-bottom:1px solid var(--line);white-space:nowrap}
.hi td{padding:9px 6px;text-align:right;border-bottom:1px solid rgba(63,107,53,.13);white-space:nowrap}
.hi th:nth-child(1),.hi td:nth-child(1){text-align:center;width:36px;color:var(--ink2)}
.hi th:nth-child(2),.hi td:nth-child(2){text-align:left}
.hi td:nth-child(2){max-width:0;width:44%;overflow:hidden;text-overflow:ellipsis}
.hi td b{font-weight:700;margin-right:8px}
.hi td small{color:var(--ink2);font-size:12.5px}
.hi .top3 td:nth-child(1){color:#8a6414;font-weight:700;font-size:16px}
.up{color:#c0392b}.dn_{color:#2d5fa8}
@media(max-width:640px){
  #panel{padding:0}
  #panel .box{height:100%;border-radius:0;border:0}
  #panel .top{padding:10px 8px 8px 14px;gap:6px}
  #panel .top h2{font-size:17px}
  #panel .top.three h2{display:none}#panel .top.three .tabs{margin-left:0}
  .pt{padding:8px 10px}
  #panel .body{padding:12px 10px 24px;flex:1}
  .hi td,.hi th{padding-left:4px;padding-right:4px}
  .hi td:nth-child(2) small{display:block;overflow:hidden;text-overflow:ellipsis}
}
@media(prefers-reduced-motion:reduce){.sol .cd{transition:none}}
`;
const el = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt !== undefined) e.textContent = txt; return e; };
const mmss = s => `${Math.floor(s/60)}:${String(Math.floor(s%60)).padStart(2,'0')}`;
const btn = (cls, txt, fn) => { const b = el('button', cls, txt); b.type = 'button'; b.addEventListener('click', fn); return b; };

export const FEED = { news: [], newsAt: 0, highs: null, highsAt: 0, loadedAt: 0 };
export async function loadFeed(){
  for (const url of ['https://raw.githubusercontent.com/kwei958/mirror-lake/main/feed.json', 'feed.json']){
    try {
      const r = await fetch(url, { cache: 'no-store' }); if (!r.ok) continue;
      const d = await r.json(); if (!Array.isArray(d.news)) continue;
      FEED.news = d.news.filter(n => n && typeof n.t === 'string' && (n.k === undefined || typeof n.k === 'string') && typeof n.u === 'string' && n.u.startsWith('https://'));
      FEED.newsAt = d.newsAt; FEED.highs = d.highs && Array.isArray(d.highs.list) ? d.highs : null; FEED.highsAt = d.highsAt; FEED.loadedAt = Date.now();
      return true;
    } catch(e){}
  }
  return false;
}
export const ago = ts => { const m = Math.max(0, Math.round((Date.now()/1000 - ts)/60)); return m < 1 ? '방금' : m < 60 ? `${m}분 전` : m < 1440 ? `${Math.round(m/60)}시간 전` : `${Math.round(m/1440)}일 전`; };
const stamp = ts => ts ? new Date(ts*1000).toLocaleString('ko-KR', { month:'numeric', day:'numeric', hour:'numeric', minute:'2-digit' }) : '';

// ---------------- minesweeper ----------------
const LEVELS = { easy: ['초급', 9, 9, 10], mid: ['중급', 16, 16, 40], hard: ['고급', 30, 16, 99] };
const LOSE = ['지뢰를 밟았어요. 분산투자였다면 괜찮았을 텐데요.', '여기가 바닥인 줄 알았는데 지뢰였네요.', '손절은 빠를수록 좋습니다. 한 판 더 해 보세요.', '실적 발표 전날의 풀매수 같은 한 수였어요.'];
function minesweeper(body, store){
  let lv = LEVELS[store.get('mk_ms_lv')] ? store.get('mk_ms_lv') : 'easy', flagMode = false;
  let W, H, M, mine, open, flag, cells, started, over, left, secs, clock = 0;
  const bar = el('div', 'bar'), wrap = el('div', 'ms-wrap'), msg = el('div', 'msg');
  const lvb = Object.entries(LEVELS).map(([k, v]) => { const b = btn('pt', v[0], () => { lv = k; store.set('mk_ms_lv', k); fresh(); }); b.dataset.k = k; return b; });
  const sMine = el('span', 'stat'), sTime = el('span', 'stat');
  const fb = btn('pb', '🚩 깃발 꽂기', () => { flagMode = !flagMode; fb.classList.toggle('on', flagMode); });
  bar.append(...lvb, el('span', 'sp'), sMine, sTime, fb, btn('pb', '새 게임', () => fresh()));
  body.append(bar, wrap, msg, el('div', 'foot', matchMedia('(pointer:coarse)').matches
    ? '칸을 누르면 열리고, 길게 누르면 깃발이 꽂혀요. 깃발을 다 꽂은 숫자를 누르면 주변이 한꺼번에 열려요.'
    : '왼쪽 클릭으로 열고, 오른쪽 클릭으로 깃발을 꽂아요. 깃발을 다 꽂은 숫자를 누르면 주변이 한꺼번에 열려요.'));
  const near = i => { const x = i % W, y = (i/W)|0, r = []; for (let dy=-1;dy<=1;dy++) for (let dx=-1;dx<=1;dx++){ const a=x+dx, b=y+dy; if ((dx||dy) && a>=0 && b>=0 && a<W && b<H) r.push(b*W+a); } return r; };
  const cnt = i => near(i).reduce((s, j) => s + mine[j], 0);
  const best = () => +store.get('mk_ms_best_' + lv) || 0;
  const hud = () => { sMine.innerHTML = `남은 지뢰 <b>${M - flag.reduce((a,b)=>a+b,0)}</b>`; sTime.innerHTML = `시간 <b>${mmss(secs)}</b>`; };
  function fresh(){
    let [, w, h, m] = LEVELS[lv]; if (w > h && innerWidth < 760) [w, h] = [h, w];
    W = w; H = h; M = m; const n = W*H;
    mine = new Uint8Array(n); open = new Uint8Array(n); flag = new Uint8Array(n); started = over = false; left = n - M; secs = 0;
    lvb.forEach(b => b.classList.toggle('on', b.dataset.k === lv));
    const g = el('div', 'ms'); const c = Math.max(24, Math.min(36, Math.floor(((wrap.clientWidth || 340) - 8)/W) - 1));
    g.style.setProperty('--c', c + 'px'); g.style.gridTemplateColumns = `repeat(${W},${c}px)`;
    cells = Array.from({ length: n }, (_, i) => { const d = el('i'); d.dataset.i = i; g.appendChild(d); return d; });
    wrap.replaceChildren(g); msg.className = 'msg'; msg.textContent = best() ? `${LEVELS[lv][0]} 최고 기록 ${mmss(best())}` : '첫 칸은 언제나 안전해요.';
    let press = null;
    const at = e => { const t = e.target.closest('i'); return t && t.dataset.i !== undefined ? +t.dataset.i : -1; };
    g.addEventListener('contextmenu', e => { e.preventDefault(); if (e.pointerType === 'touch' || (press && press.touch)) return; const i = at(e); if (i >= 0) mark(i); });
    g.addEventListener('pointerdown', e => {
      if (e.button) return; const i = at(e); if (i < 0) return;
      press = { i, x: e.clientX, y: e.clientY, touch: e.pointerType !== 'mouse', done: false };
      if (press.touch){ const p = press; p.t = setTimeout(() => { if (press === p){ p.done = true; mark(i); if (navigator.vibrate) navigator.vibrate(25); } }, 380); }
    });
    g.addEventListener('pointermove', e => { if (press && Math.hypot(e.clientX-press.x, e.clientY-press.y) > 10){ clearTimeout(press.t); press.done = true; } });
    g.addEventListener('pointercancel', () => { if (press){ clearTimeout(press.t); press = null; } });
    g.addEventListener('pointerup', e => { if (!press || e.button) return; clearTimeout(press.t); const p = press; setTimeout(() => { if (press === p) press = null; }, 60); if (!p.done && at(e) === p.i) flagMode && !open[p.i] ? mark(p.i) : dig(p.i); });
    hud();
  }
  function mark(i){ if (over || open[i]) return; flag[i] ^= 1; cells[i].textContent = flag[i] ? '🚩' : ''; hud(); }
  function dig(i){
    if (over || flag[i]) return;
    if (!started){
      started = true; const safe = new Set([i, ...near(i)]); let k = M;
      while (k){ const j = (Math.random()*W*H)|0; if (!mine[j] && !safe.has(j)){ mine[j] = 1; k--; } }
    }
    if (open[i]){ const nb = near(i); if (cnt(i) && nb.reduce((s,j)=>s+flag[j],0) === cnt(i)) nb.forEach(j => { if (!open[j] && !flag[j] && !over) reveal(j); }); }
    else reveal(i);
    if (!over && !left){
      over = true; const s = Math.max(1, Math.floor(secs)), rec = !best() || s < best(); if (rec) store.set('mk_ms_best_' + lv, String(s));
      cells.forEach((c, j) => { if (mine[j]) c.textContent = '🚩'; });
      msg.className = 'msg win'; msg.textContent = `지뢰를 모두 피했어요! ${mmss(s)}${rec ? ' · 새 최고 기록' : ` · 최고 기록 ${mmss(best())}`}`;
    }
    hud();
  }
  function reveal(i){
    if (mine[i]){ over = true; cells.forEach((c, j) => { if (mine[j] && !flag[j]){ c.textContent = '💣'; c.classList.add('o'); } else if (flag[j] && !mine[j]) c.classList.add('w'); }); cells[i].classList.add('b'); msg.textContent = LOSE[(Math.random()*LOSE.length)|0]; return; }
    const q = [i];
    while (q.length){ const j = q.pop(); if (open[j] || flag[j]) continue; open[j] = 1; left--; const n = cnt(j); cells[j].className = 'o' + (n ? ' n' + n : ''); if (n) cells[j].textContent = n; else q.push(...near(j)); }
  }
  fresh();
  clock = setInterval(() => { if (started && !over && !document.hidden){ secs = Math.min(5999, secs + 1); hud(); } }, 1000);
  return () => clearInterval(clock);
}

// ---------------- solitaire (Klondike) ----------------
const SUIT = ['♠\uFE0E','♥\uFE0E','♣\uFE0E','♦\uFE0E'], RANK = ['','A','2','3','4','5','6','7','8','9','10','J','Q','K'];
const rankOf = c => c.id % 13 + 1, suitOf = c => (c.id/13)|0, topOf = p => p[p.length-1];
// piles: 0 stock, 1 waste, 2-5 foundations, 6-12 columns. Columns go down by one, whatever the colour.
function fitsOn(P, c, n, k){
  const t = topOf(P[k]);
  if (k > 5) return t ? !!t.up && rankOf(t) === rankOf(c) + 1 : rankOf(c) === 13;
  return k > 1 && n === 1 && (t ? suitOf(t) === suitOf(c) && rankOf(c) === rankOf(t) + 1 : rankOf(c) === 1);
}
function turnStock(P, n){
  if (P[0].length) for (let i = 0; i < n && P[0].length; i++){ const c = P[0].pop(); c.up = 1; P[1].push(c); }
  else { P[0] = P[1].reverse().map(c => ({ id: c.id, up: 0 })); P[1] = []; }
}
// Plays the board out many times by the real rules; returns a full winning list of moves, or null. A move is [from, index, to], or 0 for the stock.
export function solve(P0, draw, tries){
  const src = JSON.stringify(P0);
  for (let t = 0; t < tries; t++){
    const P = JSON.parse(src), log = []; let idle = 0;
    const go = (f, i, to) => { P[to].push(...P[f].splice(i)); if (f > 5 && P[f].length) topOf(P[f]).up = 1; log.push([f, i, to]); idle = 0; };
    while (log.length < 700){
      if (P[2].length + P[3].length + P[4].length + P[5].length === 52) return log;
      const A = [], B = [], C = [];
      for (const f of [1,6,7,8,9,10,11,12]){ const c = topOf(P[f]); if (c) for (let k = 2; k < 6; k++) if (fitsOn(P, c, 1, k)){ A.push([f, P[f].length-1, k]); break; } }
      const king = (P[1].length && rankOf(topOf(P[1])) === 13) || P.slice(6).some(p => { const i = p.findIndex(c => c.up); return i > 0 && rankOf(p[i]) === 13; });
      for (let f = 6; f < 13; f++){
        const p = P[f], i = p.findIndex(c => c.up); if (i < 0) continue;
        for (let k = 6; k < 13; k++){
          if (k === f) continue;
          if ((i > 0 || (king && rankOf(p[0]) !== 13)) && fitsOn(P, p[i], p.length - i, k)) B.push([f, i, k]);
          for (let j = i + 1; j < p.length; j++) if (fitsOn(P, p[j], p.length - j, k) && [2,3,4,5].some(q => fitsOn(P, p[j-1], 1, q))) B.push([f, j, k]);
        }
      }
      if (P[1].length) for (let k = 6; k < 13; k++) if (fitsOn(P, topOf(P[1]), 1, k)) C.push([1, P[1].length-1, k]);
      const r = Math.random(), pick = a => a[(Math.random()*a.length)|0];
      const m = A.length && r < .93 ? pick(A) : B.length && r < .97 ? pick(B) : C.length && Math.random() < .75 ? pick(C) : null;
      if (m) go(...m);
      else { if (!P[0].length && !P[1].length){ if (!A.length && !B.length) break; continue; } if (++idle > (P[0].length + P[1].length)/draw*2 + 4) break; turnStock(P, draw); log.push(0); }
    }
  }
  return null;
}
export function dealBoard(draw){
  for (;;){
    const d = Array.from({ length: 52 }, (_, id) => ({ id, up: 0 })); for (let i = 51; i; i--){ const j = (Math.random()*(i+1))|0; [d[i], d[j]] = [d[j], d[i]]; }
    const P = Array.from({ length: 13 }, () => []);
    for (let c = 0; c < 7; c++) for (let k = 0; k <= c; k++){ const x = d.pop(); x.up = k === c ? 1 : 0; P[6+c].push(x); }
    P[0] = d; if (solve(P, draw, 12)) return P;   // only boards with a proven solution are dealt
  }
}
// The classic finish: cards leap off the piles and bounce away, leaving trails.
function cascade(cards, from, cw, ch){
  const host = document.getElementById('panel'), cv = el('canvas', 'casc'), D = Math.min(devicePixelRatio || 1, 2), W = host.clientWidth, H = host.clientHeight;
  cv.width = W*D; cv.height = H*D; host.append(cv); const c = cv.getContext('2d'); c.scale(D, D);
  const art = id => { const o = el('canvas'); o.width = cw*D; o.height = ch*D; const g = o.getContext('2d'); g.scale(D, D); g.fillStyle = '#fffdf4'; g.strokeStyle = '#8d9580'; g.beginPath(); g.roundRect(.5, .5, cw-1, ch-1, 6); g.fill(); g.stroke();
    g.fillStyle = ((id/13)|0) % 2 ? '#b9342a' : '#26301f'; g.textBaseline = 'top'; g.font = `700 ${cw*.31}px Georgia,serif`; g.fillText(RANK[id%13+1] + SUIT[(id/13)|0], cw*.07, ch*.05); g.font = `${cw*.62}px Georgia,serif`; g.textAlign = 'right'; g.textBaseline = 'bottom'; g.fillText(SUIT[(id/13)|0], cw*.92, ch*.97); return o; };
  const queue = []; for (let r = 12; r >= 0; r--) for (let f = 0; f < 4; f++) queue.push({ id: from[f].suit*13 + r, x: from[f].x, y: from[f].y });
  const fly = []; let raf = 0, last = performance.now(), wait = 0, dead = false;
  const end = () => { if (dead) return; dead = true; cancelAnimationFrame(raf); cv.style.opacity = 0; setTimeout(() => cv.remove(), 700); };
  const tick = now => {
    let dt = Math.min(.05, (now - last)/1000); last = now; wait -= dt;
    if (wait <= 0 && queue.length){ const q = queue.shift(); wait = .15; cards[q.id].style.visibility = 'hidden'; const dir = Math.random() < .6 ? -1 : 1; fly.push({ ...q, im: art(q.id), vx: dir*(90 + Math.random()*260), vy: -Math.random()*260 }); }
    for (; dt > 0; dt -= .0125) for (const f of fly){ const h = Math.min(dt, .0125); f.vy += 1500*h; f.x += f.vx*h; f.y += f.vy*h; if (f.y > H - ch){ f.y = H - ch; f.vy *= -.78; } c.drawImage(f.im, f.x, f.y, cw, ch); }
    for (let i = fly.length; i--;) if (fly[i].x < -cw || fly[i].x > W) fly.splice(i, 1);
    if (queue.length || fly.length) raf = requestAnimationFrame(tick); else setTimeout(end, 900);
  };
  cv.addEventListener('pointerdown', e => { e.stopPropagation(); end(); }); raf = requestAnimationFrame(tick); return end;
}
function solitaire(body, store){
  let stopCascade = null, plan = null;
  let S, undo = [], cw = 60, ch = 84, gap = 8, drag = null, clock = 0, z = 1;
  const bar = el('div', 'bar'), bd = el('div', 'sol'), msg = el('div', 'msg');
  const sTime = el('span', 'stat'), sMove = el('span', 'stat');
  const bU = btn('pb', '↶ 되돌리기', () => { if (undo.length && !S.won){ const t = S.t, m = S.moves; S = JSON.parse(undo.pop()); S.t = t; S.moves = m + 1; done(); } });
  const bH = btn('pb', '힌트', hint), bR = btn('pb', '처음부터', () => { if (S.d0){ const P = JSON.parse(S.d0); start(P, S.draw); } });
  const bA = btn('pb on', '자동으로 마무리', finish); bA.style.display = 'none';
  const b1 = btn('pt', '1장씩', () => deal(1)), b3 = btn('pt', '3장씩', () => deal(3));
  bar.append(b1, b3, el('span', 'sp'), sMove, sTime, bA, bH, bU, bR, btn('pb', '새 게임', () => deal(S.draw)));
  body.append(bar, bd, msg, el('div', 'foot', '카드를 끌어 옮기거나 한 번 누르면 갈 수 있는 자리로 옮겨 가요. 색과 무늬에 상관없이 큰 수에서 작은 수로 차례차례 쌓고(빈 줄에는 K), 위쪽 네 칸에 같은 무늬를 A부터 K까지 모으면 끝나요. 모든 판은 풀 수 있는 것만 나와요. 막히면 힌트를 눌러 보세요. 하던 판은 저장돼서 다음에 이어 할 수 있어요.'));
  const slots = [], cards = [];
  for (let i = 0; i < 13; i++){ const s = el('div', 'slot' + (i === 0 ? ' stock' : ''), i === 0 ? '↻' : i > 1 && i < 6 ? 'A' : ''); slots.push(s); bd.appendChild(s); }
  for (let id = 0; id < 52; id++){
    const r = id % 13 + 1, s = (id/13)|0, c = el('div', 'cd' + (s % 2 ? ' red' : '')); const a = el('div', 'a', RANK[r]); a.appendChild(el('span', '', SUIT[s]));
    c.append(a, el('div', 'm', SUIT[s])); c.dataset.id = id; cards.push(c); bd.appendChild(c);
  }
  const rk = rankOf, last = topOf, fits = (c, n, k) => fitsOn(S.p, c, n, k);
  const snap = () => { undo.push(JSON.stringify(S)); if (undo.length > 300) undo.shift(); };
  function deal(draw){ start(dealBoard(draw), draw); }
  function start(P, draw){
    if (stopCascade) stopCascade(); stopCascade = null;
    S = { v: 2, draw, d0: JSON.stringify(P), p: P, moves: 0, t: 0, won: false }; undo = []; msg.className = 'msg'; msg.textContent = ''; done();
  }
  function say(t){ msg.className = 'msg'; msg.textContent = t; }
  const STUCK = '이 상태로는 끝까지 가는 길이 보이지 않아요. 몇 수 되돌리거나 처음부터 해 보세요.';
  function hint(){
    if (S.won) return; const m = (solve(S.p, S.draw, 400) || [])[0];
    if (m === undefined){ say(STUCK); return; }
    const glow = e => { e.classList.remove('hint'); void e.offsetWidth; e.classList.add('hint'); setTimeout(() => e.classList.remove('hint'), 1900); };
    if (m === 0){ const t = last(S.p[0]); glow(t ? cards[t.id] : slots[0]); say(t ? '왼쪽 위 카드 더미를 넘겨 보세요.' : '왼쪽 위 ↻를 눌러 더미를 다시 돌려 보세요.'); return; }
    const [f, i, to] = m, c = S.p[f][i], t = last(S.p[to]); S.p[f].slice(i).forEach(x => glow(cards[x.id])); glow(t ? cards[t.id] : slots[to]);
    const nm = x => SUIT[suitOf(x)] + RANK[rk(x)]; say(to < 6 ? `${nm(c)} 카드를 위쪽 칸으로 올려 보세요.` : t ? `${nm(c)} 카드를 ${nm(t)} 위로 옮겨 보세요.` : `${nm(c)} 카드를 빈 줄로 옮겨 보세요.`);
  }
  function done(){
    for (let k = 6; k < 13; k++){ const t = last(S.p[k]); if (t) t.up = 1; }
    const won = !S.won && [2,3,4,5].every(k => S.p[k].length === 13); if (won){
      S.won = true; const n = (+store.get('mk_sol_wins') || 0) + 1, b = +store.get('mk_sol_best') || 0, s = Math.max(1, S.t); store.set('mk_sol_wins', String(n)); if (!b || s < b) store.set('mk_sol_best', String(s));
      msg.className = 'msg win'; msg.textContent = `52장을 모두 정리했어요! ${mmss(s)} · ${S.moves}번 · 통산 ${n}승${!b || s < b ? ' · 새 최고 기록' : ''}`;
    }
    store.set('mk_sol', S.won ? '' : JSON.stringify(S));
    plan = !S.won && S.p.slice(6).every(p => p.every(c => c.up)) && S.p[0].length + S.p[1].length + S.p.slice(6).reduce((n, p) => n + p.length, 0) ? solve(S.p, S.draw, 60) : null;
    draw();
    if (won && !matchMedia('(prefers-reduced-motion:reduce)').matches) setTimeout(() => { if (!body.isConnected || !S.won) return;
      const h = document.getElementById('panel').getBoundingClientRect(); for (let k = 2; k < 6; k++) S.p[k].forEach(c => cards[c.id].style.visibility = '');
      stopCascade = cascade(cards, [2,3,4,5].map(k => { const r = slots[k].getBoundingClientRect(); return { suit: suitOf(S.p[k][0]), x: r.left - h.left, y: r.top - h.top }; }), cw, ch); }, 350);
  }
  const X = i => gap + i*(cw + gap);
  const pos = k => k === 0 ? [X(0), gap] : k === 1 ? [X(1), gap] : k < 6 ? [X(k+1), gap] : [X(k-6), gap*2 + ch + 6];
  function colYs(k){
    const p = S.p[k], room = bd.clientHeight - pos(k)[1] - ch - gap; let u = cw*.42, d = cw*.17;
    const need = p.slice(0, -1).reduce((s, c) => s + (c.up ? u : d), 0); if (need > room){ const f = room/need; u *= f; d *= f; }
    const ys = []; let y = pos(k)[1]; for (const c of p){ ys.push(y); y += c.up ? u : d; } return ys;
  }
  function draw(){
    z = 1;
    S.p.forEach((p, k) => {
      const [x, y] = pos(k), ys = k > 5 ? colYs(k) : null;
      p.forEach((c, i) => {
        const e = cards[c.id]; let cx = x, cy = ys ? ys[i] : y; if (k === 1) cx += Math.max(0, i - Math.max(0, p.length - 3)) * cw*.26;
        e.style.transform = `translate(${cx}px,${cy}px)`; e.style.zIndex = z++; e.classList.toggle('dn', !c.up); e.classList.remove('drag'); e.style.visibility = (k < 6 && k !== 1 && i < p.length - 2) || (k === 1 && i < p.length - 4) ? 'hidden' : '';
      });
    });
    b1.classList.toggle('on', S.draw === 1); b3.classList.toggle('on', S.draw === 3); bU.disabled = !undo.length || S.won; bR.disabled = !S.d0;
    bA.style.display = plan ? '' : 'none'; bH.disabled = S.won;
    stat();
  }
  const stat = () => { sMove.innerHTML = `이동 <b>${S.moves}</b>`; sTime.innerHTML = `시간 <b>${mmss(S.t)}</b>`; };
  function layout(){
    const w = Math.min(760, body.clientWidth - parseFloat(getComputedStyle(body).paddingLeft)*2); gap = w < 480 ? 5 : 10; cw = Math.floor(Math.min(86, (w - gap*8)/7)); ch = Math.round(cw*1.4);
    bd.style.width = (cw*7 + gap*8) + 'px'; bd.style.margin = '0 auto'; bd.style.height = Math.round(gap*3 + ch*2 + 6 + cw*(w < 480 ? 4.6 : 3)) + 'px'; bd.style.setProperty('--w', cw + 'px');
    for (const e of [...cards, ...slots]){ e.style.width = cw + 'px'; e.style.height = ch + 'px'; }
    slots.forEach((s, k) => { const [x, y] = pos(k); s.style.left = x + 'px'; s.style.top = y + 'px'; }); slots[1].style.visibility = 'hidden';
    draw();
  }
  function flip(){
    if (S.won || (!S.p[0].length && !S.p[1].length)) return; const again = !S.p[0].length; snap(); S.moves++; turnStock(S.p, S.draw); say(''); done();
    if (again && !solve(S.p, S.draw, 250)) say(STUCK);
  }
  function move(from, i, to){ snap(); S.moves++; say(''); S.p[to].push(...S.p[from].splice(i)); done(); }
  function finish(){
    const todo = plan; if (!todo) return; let n = S.moves;
    const step = () => { if (!body.isConnected || S.won || S.moves !== n || !todo.length) return; const m = todo.shift(); n++; m ? move(...m) : flip(); setTimeout(step, m ? 85 : 45); }; step();
  }
  const find = id => { for (let k = 0; k < 13; k++){ const i = S.p[k].findIndex(c => c.id === id); if (i >= 0) return [k, i]; } };
  bd.addEventListener('pointerdown', e => {
    if (e.button || drag || S.won) return; const t = e.target.closest('.cd,.slot'); if (!t) return;
    if (t === slots[0]){ flip(); return; } if (!t.dataset.id) return;
    const [k, i] = find(+t.dataset.id), p = S.p[k]; if (k === 0){ flip(); return; }
    if (!p[i].up || (k < 6 && i !== p.length - 1)) return;
    const r = bd.getBoundingClientRect(), els = p.slice(i).map(c => cards[c.id]);
    drag = { k, i, x: e.clientX, y: e.clientY, r, els, at: els.map(c => { const m = new DOMMatrix(getComputedStyle(c).transform); return [m.e, m.f]; }), moved: false, id: e.pointerId };
    try { bd.setPointerCapture(e.pointerId); } catch(_){}
  });
  bd.addEventListener('pointermove', e => {
    if (!drag || e.pointerId !== drag.id) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y; if (!drag.moved && Math.hypot(dx, dy) < 7) return;
    if (!drag.moved){ drag.moved = true; drag.els.forEach((c, n) => { c.classList.add('drag'); c.style.zIndex = 900 + n; }); }
    drag.dx = dx; drag.dy = dy; drag.els.forEach((c, n) => c.style.transform = `translate(${drag.at[n][0]+dx}px,${drag.at[n][1]+dy}px)`);
  });
  const drop = e => {
    if (!drag || e.pointerId !== drag.id) return; const g = drag; drag = null; if (e.type === 'pointercancel'){ draw(); return; }
    const c = S.p[g.k][g.i], n = S.p[g.k].length - g.i; let to = 0;
    if (g.moved){
      const x = g.at[0][0] + g.dx, y = g.at[0][1] + g.dy; let bestA = 0;
      for (let k = 2; k < 13; k++){ if (k === g.k || !fits(c, n, k)) continue; const [px, py] = pos(k), ys = k > 5 ? colYs(k) : [py], bottom = (ys.length ? ys[ys.length-1] : py) + ch;
        const a = Math.max(0, Math.min(x+cw, px+cw) - Math.max(x, px)) * Math.max(0, Math.min(y+ch, bottom + ch*.4) - Math.max(y, py)); if (a > bestA){ bestA = a; to = k; } }
    } else {
      const opts = [2,3,4,5,6,7,8,9,10,11,12].filter(k => k !== g.k && fits(c, n, k) && !(g.k > 1 && g.k < 6 && k < 6) && !(k > 5 && !S.p[k].length && g.k > 5 && g.i === 0));
      to = opts.find(k => k < 6) || opts.find(k => S.p[k].length) || opts[0] || 0;
      if (!to){ cards[c.id].animate([{ translate:'0' },{ translate:'-4px' },{ translate:'4px' },{ translate:'0' }], { duration: 180 }); return; }
    }
    to ? move(g.k, g.i, to) : draw();
  };
  bd.addEventListener('pointerup', drop); bd.addEventListener('pointercancel', drop);
  try { const o = JSON.parse(store.get('mk_sol') || 'null'); if (o && o.p && o.p.length === 13 && new Set(o.p.flat().map(c => c.id)).size === 52 && (o.v === 2 || solve(o.p, o.draw, 300))){ S = o; if (o.v !== 2){ o.v = 2; o.d0 = null; } } } catch(e){}
  if (S){ if (S.moves) msg.textContent = '지난번에 하던 판을 이어서 해요.'; } else deal(1);
  layout(); const ro = new ResizeObserver(() => { if (!drag) layout(); }); ro.observe(body);
  clock = setInterval(() => { if (S.moves && !S.won && !document.hidden){ S.t = Math.min(35999, S.t + 1); stat(); if (S.t % 5 === 0) store.set('mk_sol', JSON.stringify(S)); } }, 1000);
  return () => { clearInterval(clock); ro.disconnect(); if (stopCascade) stopCascade(); if (!S.won) store.set('mk_sol', JSON.stringify(S)); };
}

// ---------------- headlines and highs ----------------
// Headlines are shown in Korean only; one that is not translated yet waits for the next run.
export const headlines = () => { const k = FEED.news.filter(n => n.k); return k.length >= 5 ? k : FEED.news; };
function newsView(body){
  if (!FEED.news.length){ body.append(el('div', 'msg', '지금은 뉴스를 불러오지 못했어요. 잠시 뒤에 다시 열어 주세요.')); return; }
  const ul = el('ul', 'nw'); for (const n of headlines()){ const li = el('li'); li.append(el('time', '', ago(n.ts)), el('span', '', n.k || n.t)); if (typeof n.s === 'string' && !n.s.endsWith('yahoo.com')) li.lastChild.append(el('small', 'by', n.s)); ul.append(li); }
  body.append(ul, el('div', 'foot', `출처 Yahoo Finance 뉴스 피드(다른 언론사 기사는 옆에 표시) · ${stamp(FEED.newsAt)}에 가져옴 · 제목은 AI 자동 번역이라 어색하거나 틀릴 수 있어요.`));
}
let sortBy = 'm';
function highsView(body){
  const H = FEED.highs;
  if (!H){ body.append(el('div', 'msg', '지금은 신고가 목록을 불러오지 못했어요. 잠시 뒤에 다시 열어 주세요.')); return; }
  const bar = el('div', 'bar'), tb = el('table', 'hi'), [, mo, dd] = H.asOf.split('-');
  const S = { m: '시가총액순', c: '하루 등락률순', y: '1년 상승률순' }, bs = Object.entries(S).map(([k, t]) => btn('pt', t, () => { sortBy = k; fill(); }));
  const cnt = el('span', 'stat'); cnt.innerHTML = `${+mo}월 ${+dd}일 <b>${H.total}</b>종목`; bar.append(...bs, el('span', 'sp'), cnt);
  const pc = v => { const td = el('td', v == null ? '' : v >= 0 ? 'up' : 'dn_', v == null ? '–' : (v >= 0 ? '+' : '') + v.toFixed(Math.abs(v) >= 100 ? 0 : 1) + '%'); return td; };
  function fill(){
    bs.forEach((b, i) => b.classList.toggle('on', Object.keys(S)[i] === sortBy));
    const head = el('tr'); for (const t of ['', '종목', '현재가', '하루', sortBy === 'm' ? '시총' : '1년']) head.append(el('th', '', t));
    const rows = [...H.list].sort((a, b) => (b[sortBy] ?? -1e9) - (a[sortBy] ?? -1e9)).map((x, i) => {
      const tr = el('tr', i < 3 ? 'top3' : ''), nm = el('td'); nm.append(el('b', '', x.s), el('small', '', x.n + (x.i === 'N' ? ' · 나스닥100' : x.i === 'SN' ? ' · S&P 500·나스닥100' : x.i ? ' · S&P 500' : ''))); nm.title = x.n;
      tr.append(el('td', '', String(i+1)), nm, el('td', '', '$' + x.p.toLocaleString('en-US', { minimumFractionDigits:2 })), pc(x.c), sortBy === 'm' ? el('td', '', x.m >= 1000 ? `$${(x.m/1000).toFixed(2)}조` : `$${Math.round(x.m*10).toLocaleString('en-US')}억`) : pc(x.y)); return tr; });
    tb.replaceChildren(head, ...rows);
  }
  const cond = el('div', 'cond'); cond.append(el('b', '', 'S&P 500 · 나스닥100 종목만'), el('span', '', `두 지수에 든 ${H.scanned.toLocaleString()}종목 중 이날 장중에 최근 52주 최고가를 새로 쓴 종목이에요.`)); body.append(cond);
  if (!H.list.length) body.append(bar, el('div', 'msg', '이날은 52주 신고가를 새로 쓴 종목이 아직 없어요. 이런 날은 호수를 한 바퀴 걸어 보세요.')); else body.append(bar, tb);
  fill();
  body.append(el('div', 'foot', `시세 Yahoo Finance · ${stamp(FEED.highsAt)}에 가져옴${H.open ? ' · 장중이라 바뀔 수 있어요' : ''}. 정보 제공용이며 매수·매도 추천이 아니에요.`));
}

// ---------------- the panel ----------------
export function createPanel({ store, onOpen, onClose, grove }){
  document.head.append(el('style', '', CSS + GROVE_CSS + MARKET_CSS));
  const root = el('div'); root.id = 'panel'; root.setAttribute('role', 'dialog'); root.setAttribute('aria-modal', 'true');
  const box = el('div', 'box'), top = el('div', 'top'), h = el('h2'), tabs = el('div', 'tabs'), x = btn('x', '✕', close); x.setAttribute('aria-label', '닫기');
  let body = el('div', 'body'), stop = null, kind = null; top.append(h, tabs, x); box.append(top, body); root.append(box); document.body.append(root);
  const T = { arcade: '호숫가 오락실', news: '오늘의 헤드라인', map: '오늘의 시장', light: '오늘의 시장', highs: '오늘의 시장', grove: '나의 나무', guess: '내일의 지수', wish: '새해 소원등' };
  function swap(fn){ if (stop) stop(); stop = null; const b = el('div', 'body'); body.replaceWith(b); body = b; stop = fn(b) || null; }
  function game(g){ store.set('mk_game', g); [...tabs.children].forEach(b => b.classList.toggle('on', b.dataset.g === g)); swap(b => g === 'sol' ? solitaire(b, store) : minesweeper(b, store)); }
  async function open(k){
    if (!root.classList.contains('show')){ if (onOpen() === false) return; root.classList.add('show'); }
    if (k === 'market') k = store.get('mk_market') || 'map';
    kind = k; const mk = k === 'map' || k === 'light' || k === 'highs'; const gv = k === 'grove' || k === 'guess' || k === 'wish'; top.classList.toggle('three', mk || gv); h.textContent = T[k]; root.setAttribute('aria-label', T[k]); tabs.replaceChildren();
    if (mk){ store.set('mk_market', k); for (const [g, t] of [['map', '시장 지도'], ['light', '하이라이트'], ['highs', '52주 신고가']]) tabs.append(btn('pt' + (g === k ? ' on' : ''), t, () => open(g))); }
    if (gv) for (const [g, t] of [['grove', '나의 나무'], ['guess', '지수 맞히기'], ['wish', '소원등']]) tabs.append(btn('pt' + (g === k ? ' on' : ''), t, () => open(g)));
    if (k === 'map' || k === 'light'){ swap(b => { b.append(el('div', 'msg', '불러오는 중…')); }); await loadMap(); if (kind !== k) return; swap(k === 'map' ? mapView : lightView); }
    else if (k === 'arcade'){ for (const [g, t] of [['mine', '지뢰찾기'], ['sol', '카드놀이']]){ const b = btn('pt', t, () => game(g)); b.dataset.g = g; tabs.append(b); } game(store.get('mk_game') || 'mine'); }
    else if (gv){ await grove.ready(); if (kind !== k) return; swap(b => (k === 'grove' ? treeView : k === 'guess' ? guessView : wishView)(b, grove)); }
    else {
      const view = k === 'news' ? newsView : highsView;
      if (Date.now() - FEED.loadedAt > 600000){ if (!FEED.loadedAt) swap(b => { b.append(el('div', 'msg', '불러오는 중…')); }); else swap(view); await loadFeed(); if (kind !== k) return; }
      swap(view);
    }
    x.focus({ preventScroll: true });
  }
  function close(){ if (!root.classList.contains('show')) return; root.classList.remove('show'); kind = null; swap(() => {}); onClose(); }
  root.addEventListener('pointerdown', e => { if (e.target === root) close(); });
  addEventListener('keydown', e => { if (e.key === 'Escape') close(); });
  return { open, close };
}
