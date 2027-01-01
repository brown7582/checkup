// 엑셀·원장 파일 읽기(병원 PC 안에서만). xlsx·xls(옛 형식)·웹에서 내려받은 표(.xls 이름의 HTML)·csv·txt를 모두 행 목록으로 바꾼다.
// 결과 { rows, why }: rows가 없으면 why에 까닭(lib = 읽는 프로그램을 못 불러옴, read = 파일을 못 읽음).
(function () {
  const here = (document.currentScript && document.currentScript.src) || '';
  const LIB = here ? here.replace(/xls\.js(\?.*)?$/, 'xlsx.full.min.js') : '../xlsx.full.min.js';
  let libP = null;
  const lib = () => libP || (libP = new Promise((ok) => { if (window.XLSX) return ok(true); const s = document.createElement('script'); s.src = LIB; s.onload = () => ok(!!window.XLSX); s.onerror = () => { libP = null; ok(false); }; document.head.appendChild(s); }));
  const hangul = (t) => (t.match(/[가-힣]/g) || []).length;
  const decode = (buf) => {
    let u = ''; try { u = new TextDecoder('utf-8').decode(buf); } catch (x) {}
    const bad = (u.match(/\uFFFD/g) || []).length;
    const meta = (u.slice(0, 3000).match(/charset\s*=\s*["']?([\w-]+)/i) || [])[1] || '';
    if (/euc-?kr|ks_c_5601|cp949|ms949/i.test(meta) || (bad > 5 && bad > hangul(u) / 20)) { try { return new TextDecoder('euc-kr').decode(buf); } catch (x) {} }
    return u;
  };
  // 표를 칸 자리 그대로 행 목록으로(rowspan·colspan 칸은 빈칸으로 채워 자리를 지킴)
  const htmlRows = (text) => {
    const doc = new DOMParser().parseFromString(text, 'text/html'); const out = [];
    const tables = Array.from(doc.querySelectorAll('table')).filter((t) => !t.querySelector('table'));
    (tables.length ? tables : [doc.body]).forEach((tb) => {
      const grid = []; const trs = Array.from(tb.querySelectorAll('tr'));
      trs.forEach((tr, r) => {
        grid[r] = grid[r] || []; let c = 0;
        Array.from(tr.children).filter((x) => /^(TD|TH)$/.test(x.tagName)).forEach((td) => {
          while (grid[r][c] !== undefined) c++;
          const v = td.textContent.replace(/\u00a0/g, ' ').replace(/\s+/g, ' ').trim();
          const rs = Math.max(1, +td.getAttribute('rowspan') || 1), cs = Math.max(1, +td.getAttribute('colspan') || 1);
          for (let i = 0; i < rs; i++) { grid[r + i] = grid[r + i] || []; for (let j = 0; j < cs; j++) grid[r + i][c + j] = i === 0 && j === 0 ? v : ''; }
          c += cs;
        });
      });
      grid.forEach((g) => out.push(Array.from(g, (x) => (x === undefined ? '' : x))));
    });
    // 표 밖 제목(예: "○○약국 :: 매출원장"이 바깥 틀이나 문서 제목에 있을 때)을 맨 앞 한 줄로
    try {
      const c = doc.body ? doc.body.cloneNode(true) : null; if (c) Array.from(c.querySelectorAll('table')).filter((t) => !t.querySelector('table')).forEach((t) => t.remove());
      const head = [(doc.title || '').trim(), c ? c.textContent.replace(/\u00a0/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 300) : ''].filter(Boolean);
      if (head.length) out.unshift(head);
    } catch (x) {}
    return out;
  };
  const textRows = (t) => t.split(/\r?\n/).map((l) => l.split(l.indexOf('\t') >= 0 ? '\t' : ','));
  window.XREAD = async (f) => {
    const ab = () => (f.arrayBuffer ? f.arrayBuffer() : new Promise((ok, no) => { const r = new FileReader(); r.onload = () => ok(r.result); r.onerror = no; r.readAsArrayBuffer(f); }));
    let buf; try { buf = new Uint8Array(await ab()); } catch (x) { return { rows: null, why: 'read' }; }
    const sig = buf[0] === 0x50 && buf[1] === 0x4b ? 'zip' : buf[0] === 0xd0 && buf[1] === 0xcf ? 'ole' : '';
    if (!sig) {
      const t = decode(buf);
      if (/<(table|html|tr)[\s>]/i.test(t.slice(0, 20000))) return { rows: htmlRows(t), why: '' };
      if (!/\.xlsx?$/i.test(f.name) || hangul(t) > 20) return { rows: textRows(t), why: '' };
    }
    if (!(await lib())) return { rows: null, why: 'lib' };
    try {
      const wb = XLSX.read(buf, { type: 'array', codepage: 949, cellDates: false });
      const rows = []; wb.SheetNames.forEach((n) => { XLSX.utils.sheet_to_json(wb.Sheets[n], { header: 1, raw: false, defval: '', blankrows: false }).forEach((r) => rows.push(r.map((x) => String(x == null ? '' : x)))); });
      return { rows, why: '' };
    } catch (x) { return { rows: null, why: 'read' }; }
  };
  window.XWHY = (why, rows) => (why === 'lib' ? '엑셀을 읽는 프로그램을 불러오지 못했습니다' : why === 'read' ? '파일을 열지 못했습니다' : rows && rows.length ? '머리줄(제품명·수량)을 찾지 못했습니다 · 첫 줄 "' + rows.filter((r) => r.join('').trim()).slice(0, 2).map((r) => r.filter(Boolean).join(' ')).join(' / ').slice(0, 40) + '"' : '빈 파일입니다');
})();
