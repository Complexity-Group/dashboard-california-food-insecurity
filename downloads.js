// Saves a table as an Excel file with its sources on the first sheet, or as a ZIP with the CSV and SOURCES.txt.
// credit: {title, page, cite, license, about: [sentences], sources: [[used for, owner, title, link, license or terms]]}
const Downloads = (() => {
  const utf8 = (s) => new TextEncoder().encode(s);
  const CRC = Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xEDB88320 ^ (n >>> 1) : n >>> 1; return n >>> 0; });
  const crc32 = (b) => { let c = 0xFFFFFFFF; for (const x of b) c = CRC[(c ^ x) & 255] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; };
  const today = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };

  // ZIP without compression. files: [[name, text]]
  function zip(files, type) {
    const d = new Date(), time = d.getHours() << 11 | d.getMinutes() << 5 | d.getSeconds() >> 1, date = d.getFullYear() - 1980 << 9 | d.getMonth() + 1 << 5 | d.getDate();
    const parts = [], list = []; let at = 0, listSize = 0;
    for (const [name, text] of files) {
      const n = utf8(name), body = utf8(text);
      // version 2.0, names in UTF-8, stored
      const common = [[20, 2], [0x800, 2], [0, 2], [time, 2], [date, 2], [crc32(body), 4], [body.length, 4], [body.length, 4], [n.length, 2], [0, 2]];
      const head = bytes([[0x04034b50, 4], ...common]);
      const entry = bytes([[0x02014b50, 4], [20, 2], ...common, [0, 2], [0, 2], [0, 2], [0, 4], [at, 4]]);
      parts.push(head, n, body); list.push(entry, n);
      at += head.length + n.length + body.length; listSize += entry.length + n.length;
    }
    const end = bytes([[0x06054b50, 4], [0, 2], [0, 2], [files.length, 2], [files.length, 2], [listSize, 4], [at, 4], [0, 2]]);
    return new Blob([...parts, ...list, end], { type });
  }
  function bytes(fields) {
    const out = [];
    for (const [v, size] of fields) for (let i = 0; i < size; i++) out.push(v >>> 8 * i & 255);
    return new Uint8Array(out);
  }

  // CSV with quoted cells that can hold commas and line breaks
  function parse(text) {
    const rows = []; let row = [], cell = '', quoted = false;
    for (let i = 0; i < text.length; i++) {
      const c = text[i];
      if (quoted) { if (c !== '"') cell += c; else if (text[i + 1] === '"') { cell += '"'; i++; } else quoted = false; }
      else if (c === '"') quoted = true;
      else if (c === ',') { row.push(cell); cell = ''; }
      else if (c === '\n') { row.push(cell); rows.push(row); row = []; cell = ''; }
      else if (c !== '\r') cell += c;
    }
    if (cell || row.length) { row.push(cell); rows.push(row); }
    return rows;
  }

  const facts = (c) => [['Compiled by', 'Complexity Group'], ['Page', c.page], ['Downloaded', today()], ['How to cite', c.cite], ['License', c.license], ...c.about.map((t, i) => [i ? '' : 'About the data', t])];
  const HEAD = ['Used for', 'Owner', 'Source', 'Link', 'License or terms'];

  function text(c) {
    const out = [c.title, 'Sources and credits', ''];
    for (const [k, v] of facts(c)) out.push(k ? `${k}: ${v}` : v);
    out.push('', 'SOURCES');
    for (const r of c.sources) out.push('', `${r[1]}. ${r[2]}`, ...[0, 3, 4].map((i) => `  ${HEAD[i]}: ${r[i]}`));
    return out.join('\r\n') + '\r\n';
  }

  // ---- Excel ----
  const esc = (s) => String(s).replace(/[&<>"]/g, (m) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[m]);
  const col = (i) => (i > 25 ? String.fromCharCode(64 + Math.floor(i / 26)) : '') + String.fromCharCode(65 + i % 26);
  const XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n', NS = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main', REL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships', PKG = 'http://schemas.openxmlformats.org/package/2006';
  const PLAIN = 0, BOLD = 1, WRAP = 2, LINK = 3, TITLE = 4;
  const str = (ref, v, style) => `<c r="${ref}" s="${style}" t="inlineStr"><is><t xml:space="preserve">${esc(v)}</t></is></c>`;
  const widths = (w) => `<cols>${w.map((x, i) => `<col min="${i + 1}" max="${i + 1}" width="${x}" customWidth="1"/>`).join('')}</cols>`;

  function sourcesSheet(c) {
    const rows = [], merges = [], links = [];
    const link = (ref, url) => links.push([ref, url]);
    rows.push(str('A1', c.title, TITLE));
    for (const [k, v] of facts(c)) {
      const n = rows.length + 1, url = /^https?:\S+$/.test(v);
      rows.push((k ? str('A' + n, k, BOLD) : '') + str('B' + n, v, url ? LINK : WRAP));
      merges.push(`B${n}:E${n}`); if (url) link('B' + n, v);
    }
    rows.push(''); rows.push(HEAD.map((h, i) => str(col(i) + (rows.length + 1), h, BOLD)).join(''));
    for (const r of c.sources) {
      const n = rows.length + 1;
      rows.push(r.map((v, i) => str(col(i) + n, v, i === 3 ? LINK : WRAP)).join('')); link('D' + n, r[3]);
    }
    // merged cells do not grow with their text, so their height is set from its length
    const height = (i) => { const f = facts(c)[i - 1]; return f ? ` ht="${15 * Math.ceil(f[1].length / 150)}" customHeight="1"` : ''; };
    return [`${XML}<worksheet xmlns="${NS}" xmlns:r="${REL}"><sheetPr><pageSetUpPr fitToPage="1"/></sheetPr><sheetViews><sheetView showGridLines="0" tabSelected="1" workbookViewId="0"/></sheetViews>${widths([44, 34, 48, 46, 46])}<sheetData>${rows.map((r, i) => `<row r="${i + 1}"${height(i)}>${r}</row>`).join('')}</sheetData><mergeCells count="${merges.length}">${merges.map((m) => `<mergeCell ref="${m}"/>`).join('')}</mergeCells><hyperlinks>${links.map(([ref, url], i) => `<hyperlink ref="${ref}" r:id="rId${i + 1}"${url.includes('#') ? ` location="${esc(url.split('#')[1])}"` : ''}/>`).join('')}</hyperlinks><pageSetup orientation="landscape" fitToHeight="0"/></worksheet>`,
      `${XML}<Relationships xmlns="${PKG}/relationships">${links.map(([, url], i) => `<Relationship Id="rId${i + 1}" Type="${REL}/hyperlink" Target="${esc(url.split('#')[0])}" TargetMode="External"/>`).join('')}</Relationships>`];
  }
  function dataSheet(rows) {
    const w = rows[0].map((_, i) => Math.min(45, Math.max(...rows.map((r) => (r[i] || '').length)) + 3));
    const cell = (v, r, i) => v === '' ? '' : r && /^-?\d+(\.\d+)?$/.test(v) ? `<c r="${col(i)}${r + 1}"><v>${v}</v></c>` : str(col(i) + (r + 1), v, r ? PLAIN : BOLD);
    return `${XML}<worksheet xmlns="${NS}"><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>${widths(w)}<sheetData>${rows.map((r, n) => `<row r="${n + 1}">${r.map((v, i) => cell(v, n, i)).join('')}</row>`).join('')}</sheetData></worksheet>`;
  }
  function excel(csv, c) {
    const [sheet, rels] = sourcesSheet(c), names = ['Sources and credits', 'Data'], type = 'application/vnd.openxmlformats-officedocument.spreadsheetml', font = (x) => `<font>${x}<name val="Calibri"/></font>`;
    return zip([
      ['[Content_Types].xml', `${XML}<Types xmlns="${PKG}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="${type}.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="${type}.styles+xml"/>${names.map((_, i) => `<Override PartName="/xl/worksheets/sheet${i + 1}.xml" ContentType="${type}.worksheet+xml"/>`).join('')}</Types>`],
      ['_rels/.rels', `${XML}<Relationships xmlns="${PKG}/relationships"><Relationship Id="rId1" Type="${REL}/officeDocument" Target="xl/workbook.xml"/></Relationships>`],
      ['xl/workbook.xml', `${XML}<workbook xmlns="${NS}" xmlns:r="${REL}"><sheets>${names.map((n, i) => `<sheet name="${n}" sheetId="${i + 1}" r:id="rId${i + 1}"/>`).join('')}</sheets></workbook>`],
      ['xl/_rels/workbook.xml.rels', `${XML}<Relationships xmlns="${PKG}/relationships">${names.map((_, i) => `<Relationship Id="rId${i + 1}" Type="${REL}/worksheet" Target="worksheets/sheet${i + 1}.xml"/>`).join('')}<Relationship Id="rId3" Type="${REL}/styles" Target="styles.xml"/></Relationships>`],
      ['xl/styles.xml', `${XML}<styleSheet xmlns="${NS}"><fonts count="4">${font('<sz val="11"/>')}${font('<b/><sz val="11"/>')}${font('<u/><sz val="11"/><color rgb="FF0563C1"/>')}${font('<b/><sz val="14"/>')}</fonts><fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills><borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="5">${[[0, 0], [1, 0], [0, 1], [2, 1], [3, 0]].map(([f, wrap]) => `<xf numFmtId="0" fontId="${f}" fillId="0" borderId="0" xfId="0" applyFont="1" applyAlignment="1"><alignment vertical="top"${wrap ? ' wrapText="1"' : ''}/></xf>`).join('')}</cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>`],
      ['xl/worksheets/sheet1.xml', sheet], ['xl/worksheets/_rels/sheet1.xml.rels', rels], ['xl/worksheets/sheet2.xml', dataSheet(parse(csv))],
    ], `${type}.sheet`);
  }

  // kind: 'xlsx' or 'zip'. name: file name without its ending
  function save(kind, name, csv, credit) {
    const blob = kind === 'xlsx' ? excel(csv, credit) : zip([[name + '.csv', csv], ['SOURCES.txt', text(credit)]], 'application/zip');
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `${name}.${kind}`; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }
  return { save };
})();
