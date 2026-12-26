'use strict';
const SHEET = 'https://docs.google.com/spreadsheets/d/e/2PACX-1vTbEjf2GzChSgrtkUHaj1BwOEkDdCGzmGNl4aPxs-Gq7JBPSwRxf7I1zYMKRltGsg/pub?single=true&output=csv&gid=';
const SOURCES = { trend: ['983300747', 'data/food_insufficiency.csv'], groups: ['1619021345', 'data/by_group.csv'] };
// The first survey period ended February 5, 2024 (Census cycle 1); the sheet lists it as February 24.
const FIX_DATE = { '2024-02-24': '2024-02-05' };

const $ = (q) => document.querySelector(q);
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const day = (iso, o) => new Date(iso + 'T00:00:00').toLocaleDateString('en-US', o);
const short = (iso) => day(iso, { month: 'short', day: 'numeric' });
const long = (iso) => day(iso, { month: 'long', day: 'numeric', year: 'numeric' });
const m2 = (v) => (v == null ? '–' : (Math.round((v + 1e-9) * 100) / 100).toFixed(2));
const num = (v) => { const s = String(v ?? '').trim(); return s === '' || isNaN(s) ? null : Number(s); };

function parse(text) {
  const [head, ...lines] = text.trim().split(/\r?\n/).map((l) => l.split(',').map((c) => c.trim()));
  return lines.map((l) => Object.fromEntries(head.map((h, i) => [h, l[i]])));
}
const READ = {
  trend(text) {
    const rows = parse(text).filter((r) => /^\d{4}-\d\d-\d\d$/.test(r.date)).map((r) => ({
      date: FIX_DATE[r.date] || r.date,
      often: num(r.often_not_enough_millions), oftenAvg: num(r.often_not_enough_trend_millions),
      sometimes: num(r.sometimes_not_enough_millions), sometimesAvg: num(r.sometimes_not_enough_trend_millions),
      total: num(r.food_insufficient_total_millions),
    })).filter((r) => r.often != null && r.sometimes != null);
    for (const r of rows) r.total ??= r.often + r.sometimes;
    return rows.sort((a, b) => a.date.localeCompare(b.date));
  },
  groups: (text) => parse(text).map((r) => ({ group: (r.Group || '').toLowerCase(), name: r.Category, value: num(r.Value) }))
    .filter((r) => r.name && r.value > 0),
};
async function load(kind) {
  const [gid, file] = SOURCES[kind];
  for (const [url, live] of [[SHEET + gid, true], [file, false]]) {
    try {
      const res = await fetch(url, { cache: 'no-store', signal: AbortSignal.timeout(8000) });
      if (!res.ok) continue;
      const rows = READ[kind](await res.text());
      if (rows.length) return { rows, live };
    } catch { /* try the saved copy */ }
  }
  throw new Error('No data');
}

// Area chart. series: [{ key, color, name }], stacked from the bottom up.
function area(id, rows, series, max, { avg, W = 720, H = 300 } = {}) {
  const small = $(id).clientWidth < 480; if (small) { W = 380; H = 270; }
  const L = 30, R = 14, T = 22, B = 28, n = rows.length;
  const x = (i) => L + (W - L - R) * (n > 1 ? i / (n - 1) : 0.5), y = (v) => H - B - (H - T - B) * v / max;
  let s = '', base = rows.map(() => 0);
  for (let v = 0; v <= max; v++) s += `<line class="${v ? 'grid' : 'axis'}" x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}"/><text x="${L - 9}" y="${y(v) + 4}" text-anchor="end">${v}</text>`;
  for (const q of series) {
    const top = rows.map((r, i) => base[i] + r[q.key]);
    s += `<path d="M${top.map((v, i) => `${x(i)} ${y(v)}`).join('L')}L${base.map((v, i) => `${x(i)} ${y(v)}`).reverse().join('L')}Z" fill="${q.color}" stroke="var(--page)" stroke-width="1.5"/>`;
    base = top;
  }
  if (avg) for (const c of ['halo', 'avg']) s += `<path class="${c}" d="M${rows.map((r, i) => r[avg] == null ? null : `${x(i)} ${y(r[avg])}`).filter(Boolean).join('L')}"/>`;
  const step = small || W / n < 60 ? 2 : 1, w = (W - L - R) / Math.max(1, n - 1);
  rows.forEach((r, i) => {
    const anchor = i === n - 1 ? 'end' : i ? 'middle' : 'start', dx = i === n - 1 ? 6 : i ? 0 : -4;
    if ((n - 1 - i) % step === 0) {
      s += `<text x="${x(i) + dx}" y="${H - 8}" text-anchor="${anchor}">${short(r.date)}</text>`;
      if (!avg) s += `<text class="v" x="${x(i) + dx}" y="${y(base[i]) - 8}" text-anchor="${anchor}">${m2(base[i])}</text>`;
    }
    const tip = [`Four weeks to ${long(r.date)}`, ...series.slice().reverse().map((q) => `${q.name}: ${m2(r[q.key])} million`),
      ...(series.length > 1 ? [`Total: ${m2(r.total)} million`] : []), ...(avg && r[avg] != null ? [`Three-period average: ${m2(r[avg])} million`] : [])].join('\n');
    const a = Math.max(L, x(i) - w / 2), b = Math.min(W - R, x(i) + w / 2);
    s += `<rect class="hit" tabindex="0" role="img" aria-label="${esc(tip.replace(/\n/g, '. '))}" data-tip="${esc(tip)}" x="${a}" y="${T}" width="${b - a}" height="${H - T - B}"/>`;
  });
  $(id).innerHTML = `<svg viewBox="0 0 ${W} ${H}">${s}</svg>`;
}
function bars(id, rows) {
  const max = Math.max(...rows.map((r) => r.value)), sum = rows.reduce((t, r) => t + r.value, 0);
  $(id).innerHTML = rows.map((r) => {
    const tip = `${r.name}\n${r.value.toLocaleString('en-US')} adults\n${Math.round(100 * r.value / sum)}% of all adults without enough to eat`;
    return `<div class="row"><div class="name">${esc(r.name.replace(/(\d)\s*-\s*(\d)/, '$1–$2'))}</div><div class="bars"><div class="b" tabindex="0" role="img" aria-label="${esc(tip.replace(/\n/g, '. '))}" data-tip="${esc(tip)}"><i style="width:calc((100% - 62px)*${r.value / max});background:var(--sometimes)"></i><em>${r.value >= 1e6 ? (r.value / 1e6).toFixed(2) + 'M' : Math.round(r.value / 1e3) + 'K'}</em></div></div></div>`;
  }).join('');
}

let data;
function draw() {
  const { rows, groups } = data, a = rows[0], z = rows[rows.length - 1];
  const S = { key: 'sometimes', color: 'var(--sometimes)', name: 'Sometimes not enough' }, F = { key: 'often', color: 'var(--often)', name: 'Often not enough' };
  const top = Math.ceil(Math.max(...rows.map((r) => r.total)) + 0.1), one = Math.ceil(Math.max(...rows.map((r) => r.sometimes)) + 0.05);
  area('#c-both', rows, [F, S], top);
  area('#c-sometimes', rows, [S], one, { avg: 'sometimesAvg', W: 500, H: 290 });
  area('#c-often', rows, [F], one, { avg: 'oftenAvg', W: 500, H: 290 });
  bars('#g-race', groups.filter((g) => g.group === 'race').sort((p, q) => q.value - p.value));
  bars('#g-age', groups.filter((g) => g.group === 'age'));
  const c = Math.round(100 * (z.total / a.total - 1)), sign = (v) => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v);
  $('#when').textContent = `Four weeks to ${long(z.date)}`;
  $('#headline').innerHTML = `About <mark>${z.total.toFixed(1)} million</mark> California adults sometimes or often did not have enough to eat`;
  const low = rows.reduce((p, r) => (r.total < p.total ? r : p));
  $('#lede').textContent = `The estimate moved up and down during 2024, from a low of ${low.total.toFixed(1)} million in the four weeks to ${short(low.date)}. In the latest period, ${Math.round(100 * z.often / z.total)}% of those affected said it happened often.`;
  $('#kpis').innerHTML = [['Total', m2(z.total) + 'M', 'adults sometimes or often without enough'], ['Sometimes', m2(z.sometimes) + 'M', 'adults sometimes without enough'],
    ['Often', m2(z.often) + 'M', 'adults often without enough'], [`Change since ${short(a.date)}`, sign(c) + '%', `from ${m2(a.total)} million; may be within survey error`]]
    .map(([l, v, n]) => `<div class="kpi"><div class="l">${l}</div><div class="v">${v}</div><div class="n">${n}</div></div>`).join('');
  $('#tbl').innerHTML = '<thead><tr><th scope="col">Period ending</th><th scope="col">Sometimes</th><th scope="col">Often</th><th scope="col">Total</th></tr></thead><tbody>'
    + rows.map((r) => `<tr><th scope="row">${day(r.date, { month: 'short', day: 'numeric', year: 'numeric' })}</th><td>${m2(r.sometimes)}</td><td>${m2(r.often)}</td><td>${m2(r.total)}</td></tr>`).join('') + '</tbody>';
}
$('#csv').addEventListener('click', () => {
  if (!data) return;
  const out = ['table,item,sometimes_millions,often_millions,total_millions', ...data.rows.map((r) => ['period ending', r.date, r.sometimes, r.often, r.total].join(',')),
    ...data.groups.map((g) => [g.group, g.name, '', '', g.value / 1e6].join(','))].join('\n') + '\n';
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([out], { type: 'text/csv' })); a.download = 'california-food-insufficiency-2024.csv'; a.click();
});
const tip = $('#tip');
const show = (el, x, y) => { tip.textContent = el.dataset.tip; tip.style.opacity = 1; tip.style.left = Math.max(8, Math.min(x + 14, innerWidth - tip.offsetWidth - 8)) + 'px'; tip.style.top = Math.max(8, Math.min(y + 14, innerHeight - tip.offsetHeight - 8)) + 'px'; };
const over = (e) => { const el = e.target.closest?.('[data-tip]'); if (el) show(el, e.clientX, e.clientY); else tip.style.opacity = 0; };
document.addEventListener('pointermove', over); document.addEventListener('pointerdown', over);
document.addEventListener('focusin', (e) => { const el = e.target.closest?.('[data-tip]'); if (el && el.matches(':focus-visible')) { const r = el.getBoundingClientRect(); show(el, r.left, r.bottom - 10); } });
document.addEventListener('focusout', () => { tip.style.opacity = 0; });
let timer; addEventListener('resize', () => { clearTimeout(timer); timer = setTimeout(() => data && draw(), 150); });

Promise.all([load('trend'), load('groups')]).then(([t, g]) => {
  data = { rows: t.rows, groups: g.rows };
  draw();
  $('#status').textContent = t.live && g.live ? 'Showing live data from the Google Sheet.' : 'The Google Sheet could not be reached. Showing the saved copy.';
}).catch((e) => { console.error(e); $('#status').textContent = $('#lede').textContent = 'The data could not be loaded. Please try again later.'; });
