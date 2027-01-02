'use strict';
const $ = (q) => document.querySelector(q);
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const signed = (v, unit = '') => (v == null ? 'No data' : (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(1) + unit);
const WORDS = ['none', 'one', 'two', 'three', 'four', 'five'];
const list = (a) => (a.length < 2 ? a.join('') : a.length === 2 ? a.join(' and ') : `${a.slice(0, -1).join(', ')}, and ${a[a.length - 1]}`);

// key: the column with the direction. level and change: the columns with the figures.
const FACTORS = [
  { key: 'rent_burden', name: 'Rent burden', level: 'rent_burden_2025', change: 'rent_burden_change_since_2019', show: (v) => `${v.toFixed(1)}%`, unit: ' points', head: 'Rent burden, points' },
  { key: 'poverty', name: 'Poverty', level: 'poverty_2025', change: 'poverty_change_since_2019', show: (v) => `${v.toFixed(1)}%`, unit: ' points', head: 'Poverty, points' },
  { key: 'unemployment', name: 'Unemployment', level: 'unemployment_2025', change: 'unemployment_change_since_2019', show: (v) => `${v.toFixed(1)}%`, unit: ' points', head: 'Unemploy&shy;ment, points' },
  { key: 'calfresh_reach', name: 'CalFresh reach', level: 'calfresh_per_100_low_income_2025', change: 'calfresh_reach_change_since_2019', show: (v) => `${v.toFixed(1)} per 100`, unit: ' per 100', head: 'CalFresh reach, per 100', lowFirst: true },
  { key: 'food_affordability', name: 'Food cost compared with income', level: null, change: 'food_cost_vs_income_change_pct', unit: '%', head: 'Food cost and income, %' },
];
const COUNT = 'factors_worsened';
const DIRECTION = { worsened: 'Worsened', unclear: 'No clear change', improved: 'Improved', 'no data': 'No data' };
const COLOR = { worsened: 'var(--worse)', unclear: 'var(--same)', improved: 'var(--better)' };
const STEPS = [[1, .16, '0 or 1 worsened'], [2, .42, '2 worsened'], [3, .7, '3 worsened'], [5, 1, '4 or 5 worsened']];
const cls = (s) => (s === 'no data' ? 'none' : s);

// None of the files has a comma inside a value. Numbers become numbers, and empty cells become null.
async function read(name) {
  const res = await fetch(`data/${name}`, { cache: 'no-cache' });
  if (!res.ok) throw new Error(`${name}: ${res.status}`);
  if (name.endsWith('.json')) return res.json();
  const [head, ...lines] = (await res.text()).trim().split(/\r?\n/).map((l) => l.split(','));
  return lines.map((l) => Object.fromEntries(head.map((h, i) => [h, l[i] === '' ? null : isNaN(l[i]) ? l[i] : Number(l[i])])));
}

// ---- Five factors since 2019 ----
let rows, outlines, prices, chis;
const pick = { place: 'California', factor: COUNT };
const counties = () => rows.filter((r) => r.area !== 'California');

function headline() {
  const ca = rows.find((r) => r.area === 'California'), names = (s) => FACTORS.filter((f) => ca[f.key] === s).map((f) => f.name.replace(/^[RPUF]/, (c) => c.toLowerCase()));
  const worse = names('worsened'), better = names('improved'), same = names('unclear'), start = (s) => s[0].toUpperCase() + s.slice(1);
  $('#headline').innerHTML = `Since 2019, <mark>${WORDS[worse.length]} of five factors</mark> behind food insecurity ${worse.length === 1 ? 'has' : 'have'} worsened in California`;
  $('#lede').textContent = [worse.length && `${start(list(worse))} worsened.`, better.length && `${start(list(better))} improved.`, same.length && `${start(list(same))} showed no clear change.`].filter(Boolean).join(' ');
  $('#kpis').innerHTML = [['Rent burden', ca.rent_burden_2025.toFixed(1) + '%', `of renter households pay 30% or more of income in rent, ${signed(ca.rent_burden_change_since_2019)} points since 2019`],
    ['Unemployment', ca.unemployment_2025.toFixed(1) + '%', `average for 2025, ${signed(ca.unemployment_change_since_2019)} points since 2019`],
    ['Food cost', signed(ca.food_cost_vs_income_change_pct, '%'), 'rise in grocery prices beyond the rise in lower incomes, since 2019'],
    ['CalFresh enrollment', signed(ca.calfresh_people_change_12_months_pct, '%'), 'people enrolled, October 2025 to October 2026']]
    .map(([l, v, t]) => `<div class="kpi"><div class="l">${l}</div><div class="v">${v}</div><div class="n">${t}</div></div>`).join('');
}

function drawPlace() {
  const r = rows.find((x) => x.area === pick.place), state = pick.place === 'California';
  $('.rn').textContent = pick.place; $('#place').value = pick.place;
  $('#t-place').innerHTML = `<thead><tr><th scope="col">Factor</th><th scope="col">2025</th><th scope="col">Since 2019</th><th scope="col">Direction</th></tr></thead><tbody>${FACTORS.map((f) =>
    `<tr><th scope="row">${f.name}</th><td>${f.level ? (r[f.level] == null ? 'No data' : f.show(r[f.level])) : '–'}</td><td>${signed(r[f.change], f.unit)}</td><td class="${cls(r[f.key])}">${DIRECTION[r[f.key]]}</td></tr>`).join('')}</tbody>`;
  const cf = r.calfresh_people_change_12_months_pct;
  $('#recent').textContent = `More recently: unemployment averaged ${r.unemployment_to_nov_2026.toFixed(1)}% in the 12 months to November 2026. `
    + (cf == null ? 'CalFresh enrollment for October 2026 was not reported. ' : `CalFresh enrollment ${cf === 0 ? 'did not change' : `${cf < 0 ? 'fell' : 'rose'} ${Math.abs(cf).toFixed(1)}%`} in the year to October 2026. `)
    + (state ? 'New federal eligibility rules took effect in that period, so lower enrollment may mean lost access and not less need.' : '')
    + (r.small_county_low_detail === 'True' ? 'This small county has no yearly survey, so its rent burden and poverty changes are much less certain.' : '');
}

function drawSplit() {
  $('#split').innerHTML = FACTORS.map((f) => {
    const n = Object.keys(DIRECTION).map((s) => [s, counties().filter((r) => r[f.key] === s).length]).filter(([, v]) => v);
    const part = ([s, v]) => `<i class="${s === 'no data' ? 'none' : ''}" style="flex:${v}${COLOR[s] ? `;background:${COLOR[s]}` : ''}" data-tip="${esc(`${f.name}\n${DIRECTION[s]}: ${v} counties`)}"></i>`;
    return `<div class="row"><div class="name">${f.name}</div><div><div class="stack" aria-hidden="true">${n.map(part).join('')}</div><div class="n">${n.map(([s, v]) => `<span>${v} ${DIRECTION[s].toLowerCase()}</span>`).join('')}</div></div></div>`;
  }).join('');
}

function look(r) {
  if (pick.factor !== COUNT) return { fill: COLOR[r[pick.factor]] || null, opacity: 1 };
  return { fill: r.factors_with_data === 5 ? 'var(--worse)' : null, opacity: STEPS.find(([max]) => r[COUNT] <= max)[1] };
}
function words(r) {
  if (pick.factor === COUNT) return [r.area, `${r[COUNT]} worsened, ${r.factors_improved} improved, of ${r.factors_with_data} with data`];
  const f = FACTORS.find((x) => x.key === pick.factor);
  return [r.area, `${f.name}: ${DIRECTION[r[f.key]].toLowerCase()}`, ...(r[f.change] == null ? [] : [`Since 2019: ${signed(r[f.change], f.unit)}`])];
}
function drawMap() {
  const paths = counties().map((r) => {
    const { fill, opacity } = look(r), text = words(r);
    return `<path d="${outlines.counties[r.area]}" class="${fill ? '' : 'none'}" style="fill:${fill || 'var(--page)'};fill-opacity:${fill ? opacity : 1}" tabindex="0" role="button" aria-label="${esc(text.join('. '))}" data-place="${esc(r.area)}" data-tip="${esc(text.join('\n'))}"/>`;
  }).join('');
  const chosen = outlines.counties[pick.place];
  $('#map').innerHTML = `<svg viewBox="0 0 ${outlines.width} ${outlines.height}" role="group" aria-label="Map of California counties. The table below lists the same figures.">${paths}${chosen ? `<path class="ring" d="${chosen}"/>` : ''}</svg>`;
  $('#map-key').innerHTML = pick.factor === COUNT
    ? STEPS.map(([, o, t]) => `<span><i style="background:var(--worse);opacity:${o}"></i>${t}</span>`).join('') + '<span><i class="none"></i>Not all five have data</span>'
    : Object.keys(DIRECTION).map((s) => `<span><i${COLOR[s] ? ` style="background:${COLOR[s]}"` : ' class="none"'}></i>${DIRECTION[s]}</span>`).join('');
}

function drawTable() {
  const f = FACTORS.find((x) => x.key === pick.factor), k = f ? f.change : COUNT, way = f && f.lowFirst ? -1 : 1;
  const sorted = counties().sort((a, b) => (a[k] == null) - (b[k] == null) || way * (b[k] - a[k]) || a.area.localeCompare(b.area));
  $('#t-counties').innerHTML = `<thead><tr><th scope="col">County</th>${FACTORS.map((x) => `<th scope="col">${x.head}</th>`).join('')}<th scope="col">Factors worsened</th></tr></thead><tbody>${sorted.map((r) =>
    `<tr${r.area === pick.place ? ' class="on"' : ''}><th scope="row" data-place="${esc(r.area)}">${esc(r.area)}${r.small_county_low_detail === 'True' ? ' *' : ''}</th>${FACTORS.map((x) => `<td class="${cls(r[x.key])}">${r[x.change] == null ? '–' : signed(r[x.change])}${r[x.key] === 'worsened' || r[x.key] === 'improved' ? `<span class="hide"> ${r[x.key]}</span>` : ''}</td>`).join('')}<td>${r[COUNT]}</td></tr>`).join('')}</tbody>`;
}

function drawChis() {
  const small = $('#c-chis').clientWidth < 480, W = small ? 380 : 520, H = small ? 250 : 280, L = 38, R = 24, T = 26, B = 28, y0 = chis[0].year, y1 = chis[chis.length - 1].year;
  const x = (v) => L + 12 + (W - L - 12 - R) * (v - y0) / (y1 - y0), y = (v) => H - B - (H - T - B) * v / 60;
  let s = [0, 20, 40, 60].map((v) => `<line class="${v ? 'grid' : 'axis'}" x1="${L}" x2="${W - 4}" y1="${y(v)}" y2="${y(v)}"/><text x="${L - 7}" y="${y(v) + 4}" text-anchor="end">${v}%</text>`).join('');
  s += `<path class="ln" d="M${chis.map((r) => `${x(r.year)} ${y(r.pct)}`).join('L')}"/>`;
  chis.forEach((r, i) => {
    const last = i === chis.length - 1, words = `${r.year}\n${r.pct.toFixed(1)}% could not afford enough food`;
    s += `<circle class="pt" cx="${x(r.year)}" cy="${y(r.pct)}" r="5.5"/><text class="v" x="${x(r.year)}" y="${y(r.pct) + (last ? 21 : -12)}" text-anchor="middle">${r.pct.toFixed(1)}</text><text x="${x(r.year)}" y="${H - 7}" text-anchor="middle">${small ? `’${String(r.year).slice(2)}` : r.year}</text>`
      + `<rect class="hit" tabindex="0" role="img" aria-label="${esc(words.replace('\n', '. '))}" data-tip="${esc(words)}" x="${x(r.year) - 18}" y="${T - 18}" width="36" height="${H - T - B + 18}"/>`;
  });
  $('#c-chis').innerHTML = `<svg viewBox="0 0 ${W} ${H}">${s}</svg>`;
}

function drawPrices() {
  const max = Math.max(...prices.map((r) => r.change_2019_2026)), bar = (v, c) => `<div class="b"><i style="width:${(82 * v / max).toFixed(1)}%;background:var(--${c})"></i><em>${signed(v, '%')}</em></div>`;
  $('#prices').innerHTML = prices.map((r) => `<div class="row"><div class="name">${esc(r.area)}</div><div class="bars">${bar(r.change_2019_2025, 'same')}${bar(r.change_2019_2026, 'worse')}</div></div>`).join('');
}

// The choices are kept in the address, so that a link can open the page on one county or factor
function choose(change) {
  Object.assign(pick, change);
  const q = new URLSearchParams();
  if (pick.place !== 'California') q.set('county', pick.place);
  if (pick.factor !== COUNT) q.set('factor', pick.factor);
  history.replaceState(null, '', (String(q) ? `?${q}` : location.pathname) + location.hash);
  $('#factor').value = pick.factor;
  drawPlace(); drawMap(); drawTable();
}
$('#place').addEventListener('change', (e) => choose({ place: e.target.value }));
$('#factor').addEventListener('change', (e) => choose({ factor: e.target.value }));
document.addEventListener('click', (e) => { const el = e.target.closest?.('[data-place]'); if (el) choose({ place: el.dataset.place }); });
document.addEventListener('keydown', (e) => {
  const el = e.target.closest?.('#map [data-place]'); if (!el || (e.key !== 'Enter' && e.key !== ' ')) return;
  e.preventDefault(); const { place } = el.dataset; choose({ place }); $(`#map [data-place="${place}"]`).focus();
});

const tip = $('#tip');
const show = (el, x, y) => { tip.textContent = el.dataset.tip; tip.style.opacity = 1; tip.style.left = Math.max(8, Math.min(x + 14, innerWidth - tip.offsetWidth - 8)) + 'px'; tip.style.top = Math.max(8, Math.min(y + 14, innerHeight - tip.offsetHeight - 8)) + 'px'; };
const over = (e) => { const el = e.target.closest?.('[data-tip]'); if (el) show(el, e.clientX, e.clientY); else tip.style.opacity = 0; };
document.addEventListener('pointermove', over); document.addEventListener('pointerdown', over);
document.addEventListener('focusin', (e) => { const el = e.target.closest?.('[data-tip]'); if (el && el.matches(':focus-visible')) { const r = el.getBoundingClientRect(); show(el, r.left + r.width / 2, r.top + r.height / 2); } });
document.addEventListener('focusout', () => { tip.style.opacity = 0; });
let timer; addEventListener('resize', () => { clearTimeout(timer); timer = setTimeout(() => { if (chis) drawChis(); if (pulse) drawTrend(); }, 150); });

Promise.all(['county_tracker.csv', 'county_outlines.json', 'food_prices.csv', 'chis.csv'].map(read)).then((all) => {
  [rows, outlines, prices, chis] = all;
  const q = new URLSearchParams(location.search), names = rows.map((r) => r.area);
  $('#place').replaceChildren(...names.map((n) => new Option(n)));
  $('#factor').replaceChildren(new Option('Number of factors worsened', COUNT), ...FACTORS.map((f) => new Option(f.name, f.key)));
  if (names.includes(q.get('county'))) pick.place = q.get('county');
  if (FACTORS.some((f) => f.key === q.get('factor'))) pick.factor = q.get('factor');
  headline(); drawSplit(); drawChis(); drawPrices(); choose({});
  $('#status').textContent = 'Census figures through 2025, unemployment through November 2026, CalFresh through October 2026, prices through November 2026.';
}).catch((e) => { console.error(e); $('#status').textContent = $('#lede').textContent = 'The data could not be loaded. Please try again later.'; });

// ---- Who did not have enough to eat in 2024: the Household Pulse Survey ----
const SHEET = 'https://docs.google.com/spreadsheets/d/e/2PACX-1vTbEjf2GzChSgrtkUHaj1BwOEkDdCGzmGNl4aPxs-Gq7JBPSwRxf7I1zYMKRltGsg/pub?single=true&output=csv&gid=';
const SOURCES = { trend: ['983300747', 'data/food_insufficiency.csv'], groups: ['1619021345', 'data/by_group.csv'] };
// The first survey period ended February 5, 2024 (Census cycle 1); the sheet lists it as February 24.
const FIX_DATE = { '2024-02-24': '2024-02-05' };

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
      often: num(r.often_not_enough_millions),
      sometimes: num(r.sometimes_not_enough_millions),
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
function area(id, rows, series, max) {
  const small = $(id).clientWidth < 480, W = small ? 380 : 720, H = small ? 270 : 300;
  const L = 30, R = 14, T = 22, B = 28, n = rows.length;
  const x = (i) => L + (W - L - R) * (n > 1 ? i / (n - 1) : 0.5), y = (v) => H - B - (H - T - B) * v / max;
  let s = '', base = rows.map(() => 0);
  for (let v = 0; v <= max; v++) s += `<line class="${v ? 'grid' : 'axis'}" x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}"/><text x="${L - 9}" y="${y(v) + 4}" text-anchor="end">${v}</text>`;
  for (const q of series) {
    const top = rows.map((r, i) => base[i] + r[q.key]);
    s += `<path d="M${top.map((v, i) => `${x(i)} ${y(v)}`).join('L')}L${base.map((v, i) => `${x(i)} ${y(v)}`).reverse().join('L')}Z" fill="${q.color}" stroke="var(--page)" stroke-width="1.5"/>`;
    base = top;
  }
  const step = small || W / n < 60 ? 2 : 1, w = (W - L - R) / Math.max(1, n - 1);
  rows.forEach((r, i) => {
    const anchor = i === n - 1 ? 'end' : i ? 'middle' : 'start', dx = i === n - 1 ? 6 : i ? 0 : -4;
    if ((n - 1 - i) % step === 0) {
      s += `<text x="${x(i) + dx}" y="${H - 8}" text-anchor="${anchor}">${short(r.date)}</text>`;
      s += `<text class="v" x="${x(i) + dx}" y="${y(base[i]) - 8}" text-anchor="${anchor}">${m2(base[i])}</text>`;
    }
    const tip = [`Four weeks to ${long(r.date)}`, ...series.slice().reverse().map((q) => `${q.name}: ${m2(r[q.key])} million`),
      `Total: ${m2(r.total)} million`].join('\n');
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

let pulse;
function drawTrend() {
  const { rows } = pulse, S = { key: 'sometimes', color: 'var(--sometimes)', name: 'Sometimes not enough' }, F = { key: 'often', color: 'var(--often)', name: 'Often not enough' };
  area('#c-both', rows, [F, S], Math.ceil(Math.max(...rows.map((r) => r.total)) + 0.1));
}
function drawPulse() {
  const { rows, groups } = pulse, z = rows[rows.length - 1], low = rows.reduce((p, r) => (r.total < p.total ? r : p));
  drawTrend();
  bars('#g-race', groups.filter((g) => g.group === 'race').sort((p, q) => q.value - p.value));
  bars('#g-age', groups.filter((g) => g.group === 'age'));
  $('#pulse-note').textContent = `About ${z.total.toFixed(1)} million California adults sometimes or often did not have enough to eat in the four weeks to ${long(z.date)}. ${Math.round(100 * z.often / z.total)}% of them said it happened often. The estimate moved up and down during 2024, from a low of ${low.total.toFixed(1)} million in the four weeks to ${day(low.date, { month: 'long', day: 'numeric' })}.`;
  $('#tbl').innerHTML = '<caption>Millions of adults without enough to eat, 2024</caption><thead><tr><th scope="col">Period ending</th><th scope="col">Sometimes</th><th scope="col">Often</th><th scope="col">Total</th></tr></thead><tbody>'
    + rows.map((r) => `<tr><th scope="row">${day(r.date, { month: 'short', day: 'numeric', year: 'numeric' })}</th><td>${m2(r.sometimes)}</td><td>${m2(r.often)}</td><td>${m2(r.total)}</td></tr>`).join('') + '</tbody>';
}

// ---- Downloads: an Excel file with the sources on its first sheet, or a ZIP with the CSV and its sources ----
async function download(kind, name, csv) {
  const get = async (file) => { const res = await fetch(`data/${file}`, { cache: 'no-cache' }); if (!res.ok) throw new Error(`${file}: ${res.status}`); return res; };
  const all = await (await get('sources.json')).json(), { title, about, sources } = all.files[name];
  Downloads.save(kind, name, csv ?? await (await get(name + '.csv')).text(), { title, page: all.page, cite: all.cite, license: all.license, about: [...about, ...all.about],
    sources: sources.map((s) => [s.used_for, s.owner, s.source, s.link, s.license]) });
}
// The 2024 survey figures as the charts show them
const pulseCsv = () => ['table,item,sometimes_millions,often_millions,total_millions', ...pulse.rows.map((r) => ['period ending', r.date, r.sometimes, r.often, r.total].join(',')),
  ...pulse.groups.map((g) => [g.group, g.name, '', '', g.value / 1e6].join(','))].join('\n') + '\n';
document.querySelectorAll('button.csv').forEach((b) => b.addEventListener('click', () => {
  const name = b.dataset.file, survey = name === 'california-food-insufficiency-2024';
  if (survey && !pulse) return;
  download(b.dataset.as, name, survey ? pulseCsv() : undefined).catch((e) => { console.error(e); $('#status').textContent = 'The download could not be made. Please try again.'; });
}));
Promise.all([load('trend'), load('groups')]).then(([t, g]) => {
  pulse = { rows: t.rows, groups: g.rows };
  drawPulse();
  $('#pulse-status').textContent = t.live && g.live ? 'The 2024 survey figures are read from the Google Sheet.' : 'The Google Sheet could not be reached. The 2024 survey figures are from the saved copy.';
}).catch((e) => { console.error(e); $('#pulse-status').textContent = $('#pulse-note').textContent = 'The 2024 survey figures could not be loaded. Please try again later.'; });

// Introduction text: four lines or fewer stay in the first column; longer text runs in two.
function fitIntro(c){c.classList.add('one');let n=0;for(const p of c.children)n+=Math.round(p.offsetHeight/parseFloat(getComputedStyle(p).lineHeight));c.classList.toggle('one',n<=4)}
const introSizes=new ResizeObserver(es=>requestAnimationFrame(()=>es.forEach(e=>fitIntro(e.target))));
document.querySelectorAll('.intro .cols').forEach(c=>introSizes.observe(c));
