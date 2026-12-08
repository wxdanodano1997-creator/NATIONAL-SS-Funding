// 把教师篇论文初稿（markdown）排成 Word：五号宋体正文、黑体标题、楷体摘要、西文 Times New Roman、三线表。
const fs = require('fs');
const path = require('path');
const d = require('docx');
const [, , SRC, OUT] = process.argv;
const BASE = path.dirname(SRC);
const lines = fs.readFileSync(SRC, 'utf8').split('\n');

const TNR = 'Times New Roman';
const f = (ea) => ({ ascii: TNR, hAnsi: TNR, eastAsia: ea, cs: TNR });
const SONG = f('SimSun'), HEI = f('SimHei'), KAI = f('KaiTi');
const BODY = 21, SMALL = 18; // 五号 10.5pt，小五 9pt（半磅）

function runs(text, o = {}) {
  // *斜体* 解析
  const out = [];
  text.split(/(\*[^*]+\*)/).forEach((seg) => {
    if (!seg) return;
    const it = seg.startsWith('*') && seg.endsWith('*') && seg.length > 2;
    out.push(new d.TextRun({ text: it ? seg.slice(1, -1) : seg, italics: it || o.italics,
      bold: o.bold, font: o.font || SONG, size: o.size || BODY, color: '000000' }));
  });
  return out;
}
const sp = (b, a) => ({ before: b, after: a, line: 360, lineRule: d.LineRuleType.AUTO });
const para = (text, o = {}) => new d.Paragraph({
  children: o.children || runs(text, o), alignment: o.align || d.AlignmentType.JUSTIFIED,
  indent: o.indent === undefined ? { firstLine: 420 } : o.indent, spacing: o.spacing || sp(0, 0),
  keepNext: o.keepNext, keepLines: o.keepLines });

function table(rows) {
  const ncol = rows[0].length;
  const W = 9000;
  const vis = (t) => [...t.replace(/\*/g, '')].reduce((n, ch) => n + (/[\u2e80-\uffff]/.test(ch) ? 2 : 1), 0);
  const need = [...Array(ncol).keys()].map((j) => Math.max(j === 0 ? 9 : 6, ...rows.map((r, k) => Math.min(k === 0 ? 12 : 40, vis(r[j])))));
  const tot = need.reduce((a, b) => a + b, 0);
  const widths = need.map((n) => Math.floor(W * n / tot));
  widths[0] += W - widths.reduce((a, b) => a + b, 0);
  const thick = { style: d.BorderStyle.SINGLE, size: 12, color: '000000' };
  const thin = { style: d.BorderStyle.SINGLE, size: 6, color: '000000' };
  const none = { style: d.BorderStyle.NONE, size: 0, color: 'FFFFFF' };
  return new d.Table({
    width: { size: W, type: d.WidthType.DXA }, columnWidths: widths,
    alignment: d.AlignmentType.CENTER,
    borders: { top: none, bottom: none, left: none, right: none, insideHorizontal: none, insideVertical: none },
    rows: rows.map((r, i) => new d.TableRow({
      tableHeader: i === 0, cantSplit: true,
      children: r.map((c, j) => new d.TableCell({
        width: { size: widths[j], type: d.WidthType.DXA },
        margins: { top: 40, bottom: 40, left: 80, right: 80 },
        verticalAlign: d.VerticalAlign.CENTER,
        borders: { top: i === 0 ? thick : none, bottom: i === 0 ? thin : (i === rows.length - 1 ? thick : none), left: none, right: none },
        children: [new d.Paragraph({ children: runs(c, { size: SMALL }),
          alignment: j === 0 ? d.AlignmentType.LEFT : d.AlignmentType.CENTER, spacing: { line: 260 } })],
      })),
    })),
  });
}

const kids = [];
let i = 0, inRefs = false;
while (i < lines.length) {
  const L = lines[i].trimEnd();
  if (!L) { i++; continue; }
  if (L.startsWith('# ')) {
    kids.push(para(L.slice(2), { font: HEI, size: 32, align: d.AlignmentType.CENTER, indent: {}, spacing: sp(0, 240) }));
  } else if (L.startsWith('@en ')) {
    kids.push(para(L.slice(4), { bold: true, size: 24, align: d.AlignmentType.CENTER, indent: {}, spacing: sp(240, 240) }));
  } else if (/^【(摘要|关键词|Abstract|Keywords)】/.test(L)) {
    const m = L.match(/^【([^】]+)】(.*)$/);
    const zh = /摘要|关键词/.test(m[1]);
    const label = zh ? `${m[1]}：` : `${m[1]}: `;
    kids.push(new d.Paragraph({ alignment: d.AlignmentType.JUSTIFIED, spacing: sp(0, 60),
      children: [new d.TextRun({ text: label, font: HEI, bold: !zh, size: SMALL, color: '000000' }),
        ...runs(m[2], { font: KAI, size: SMALL })] }));
  } else if (L.startsWith('## ')) {
    inRefs = L.includes('参考文献');
    kids.push(para(L.slice(3), { font: HEI, size: 24, indent: {}, spacing: sp(240, 120), keepNext: true }));
  } else if (L.startsWith('### ')) {
    kids.push(para(L.slice(4), { font: HEI, size: BODY, indent: { firstLine: 420 }, spacing: sp(120, 60), keepNext: true }));
  } else if (L.startsWith('|')) {
    const rows = [];
    while (i < lines.length && lines[i].startsWith('|')) {
      const cells = lines[i].trim().replace(/^\||\|$/g, '').split('|').map((s) => s.trim());
      if (!cells.every((c) => /^-+$/.test(c))) rows.push(cells);
      i++;
    }
    kids.push(table(rows));
    continue;
  } else if (L.startsWith('![')) {
    const p = L.match(/\(([^)]+)\)/)[1];
    const img = fs.readFileSync(path.join(BASE, p));
    const wpx = 567, hpx = Math.round(wpx * img.readUInt32BE(20) / img.readUInt32BE(16));
    kids.push(new d.Paragraph({ alignment: d.AlignmentType.CENTER, spacing: sp(120, 60), keepNext: true,
      children: [new d.ImageRun({ type: 'png', data: img, transformation: { width: wpx, height: hpx } })] }));
  } else if (/^(表|图)\d+ /.test(L)) {
    const isTable = L.startsWith('表');
    kids.push(para(L, { font: HEI, size: SMALL, align: d.AlignmentType.CENTER, indent: {},
      spacing: isTable ? sp(180, 60) : sp(0, 60), keepNext: isTable }));
  } else if (L.startsWith('注：')) {
    kids.push(para(L, { size: SMALL, indent: {}, spacing: sp(60, 120) }));
  } else if (inRefs) {
    kids.push(para(L, { indent: { left: 420, hanging: 420 }, spacing: sp(0, 0) }));
  } else if (/^RQ\d/.test(L)) {
    const m = L.match(/^(RQ\d)\s+(.*)$/);
    kids.push(new d.Paragraph({ alignment: d.AlignmentType.JUSTIFIED, indent: { firstLine: 420 }, spacing: sp(0, 0),
      children: [new d.TextRun({ text: m[1] + '　', font: SONG, bold: true, size: BODY, color: '000000' }), ...runs(m[2])] }));
  } else {
    kids.push(para(L));
  }
  i++;
}

const doc = new d.Document({
  styles: { default: { document: { run: { font: SONG, size: BODY, color: '000000' } } } },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } },
    footers: { default: new d.Footer({ children: [new d.Paragraph({ alignment: d.AlignmentType.CENTER,
      children: [new d.TextRun({ children: [d.PageNumber.CURRENT], font: SONG, size: SMALL })] })] }) },
    children: kids,
  }],
});
d.Packer.toBuffer(doc).then((b) => fs.writeFileSync(OUT, b));
