/* 업무 도구 화면을 그리는 작은 틀 (1/1).
 * 시안(.dc.html)의 화면 글({{}}·sc-if·sc-for)과 Component 코드를 그대로 쓰고, 바뀐 곳만 고쳐 그린다.
 * 저장은 DC.store가 맡는다(병원 계정 시트의 재고·주문 스크립트). */
(function () {
  'use strict';
  class DCLogic {
    constructor(props) { this.props = props || {}; this.state = {}; }
    setState(o) {
      const next = typeof o === 'function' ? o(this.state) : o;
      const prev = this.state;
      this.state = Object.assign({}, this.state, next);
      if (this.__dc) this.__dc.changed(prev, this.state);
    }
  }
  window.DCLogic = DCLogic;

  const HOLE = /\{\{\s*([^}]*?)\s*\}\}/g;
  function look(path, scope) {
    if (path === 'true') return true;
    if (path === 'false') return false;
    const parts = path.split('.');
    let v;
    for (let i = scope.length - 1; i >= 0; i--) {
      if (scope[i] && Object.prototype.hasOwnProperty.call(scope[i], parts[0])) { v = scope[i][parts[0]]; break; }
    }
    for (let j = 1; j < parts.length && v != null; j++) v = v[parts[j]];
    return v;
  }
  function only(str) { const m = /^\s*\{\{\s*([^}]*?)\s*\}\}\s*$/.exec(str || ''); return m ? m[1] : null; }
  function fill(str, scope) { return str.replace(HOLE, (_, p) => { const v = look(p, scope); return v == null || v === false ? '' : String(v); }); }
  const EV = { onclick: 'click', onchange: 'input', onkeydown: 'keydown', oninput: 'input', onblur: 'focusout', onfocus: 'focusin' };

  function build(tpl, scope, out) {
    tpl.childNodes.forEach((n) => {
      if (n.nodeType === 3) { out.appendChild(document.createTextNode(fill(n.nodeValue, scope))); return; }
      if (n.nodeType !== 1) return;
      const tag = n.tagName.toLowerCase();
      if (tag === 'sc-if') { if (look(only(n.getAttribute('value')) || 'false', scope)) build(n, scope, out); return; }
      if (tag === 'sc-for') {
        const list = look(only(n.getAttribute('list')) || '', scope) || [];
        const as = n.getAttribute('as') || 'item';
        list.forEach((it) => build(n, scope.concat([{ [as]: it }]), out));
        return;
      }
      const el = document.createElementNS(n.namespaceURI, n.localName);
      for (const a of Array.from(n.attributes)) {
        const k = a.name, lk = k.toLowerCase();
        if (lk.startsWith('hint-')) continue;
        if (EV[lk]) { const f = look(only(a.value) || '', scope); if (typeof f === 'function') (el.__h || (el.__h = {}))[EV[lk]] = f; continue; }
        const one = only(a.value);
        if (one !== null) { const v = look(one, scope); if (v === false || v == null) continue; el.setAttribute(k, v === true ? '' : String(v)); continue; }
        el.setAttribute(k, fill(a.value, scope));
      }
      build(n, scope, el);
      out.appendChild(el);
    });
  }

  function same(a, b) { return a.nodeType === b.nodeType && a.nodeName === b.nodeName; }
  function morph(cur, nxt) {
    const a = Array.from(cur.childNodes), b = Array.from(nxt.childNodes);
    for (let i = 0; i < b.length; i++) {
      const o = a[i], n = b[i];
      if (!o) { cur.appendChild(n); continue; }
      if (!same(o, n)) { cur.replaceChild(n, o); continue; }
      if (o.nodeType === 3) { if (o.nodeValue !== n.nodeValue) o.nodeValue = n.nodeValue; continue; }
      for (const at of Array.from(o.attributes)) if (!n.hasAttribute(at.name)) o.removeAttribute(at.name);
      for (const at of Array.from(n.attributes)) if (o.getAttribute(at.name) !== at.value) o.setAttribute(at.name, at.value);
      o.__h = n.__h;
      if (o.tagName === 'INPUT' || o.tagName === 'TEXTAREA') { const v = n.getAttribute('value') || ''; if (o.value !== v) o.value = v; continue; }
      morph(o, n);
    }
    for (let j = a.length - 1; j >= b.length; j--) cur.removeChild(a[j]);
  }

  window.DC = {
    mount(opts) {
      const tplEl = document.getElementById(opts.template);
      const tpl = document.createElement('div');
      tpl.innerHTML = tplEl.innerHTML;
      const host = document.getElementById(opts.host);
      const comp = new opts.Component(opts.props || {});
      let raf = 0;
      const draw = () => {
        raf = 0;
        const vals = comp.renderVals();
        const frag = document.createElement('div');
        build(tpl, [vals], frag);
        morph(host, frag);
        host.querySelectorAll('input').forEach((i) => { if (i.hasAttribute('value') && i.value !== i.getAttribute('value') && document.activeElement !== i) i.value = i.getAttribute('value'); });
      };
      comp.__dc = {
        changed(prev, next) {
          if (opts.onChange) opts.onChange(prev, next, comp);
          if (!raf) raf = requestAnimationFrame(draw);
        }
      };
      ['click', 'input', 'keydown', 'focusout', 'focusin'].forEach((type) => {
        host.addEventListener(type, (e) => {
          let el = e.target;
          while (el && el !== host) {
            if (el.__h && el.__h[type]) { el.__h[type](e); if (e.cancelBubble) break; }
            el = el.parentNode;
          }
          if (type === 'click') flush();
          if (raf) { cancelAnimationFrame(raf); draw(); }
        });
      });
      // 다른 곳을 누르면 열린 칸을 닫기: 누른 단추가 먼저 일하고, 그 단추가 바꾸지 않은 것만 닫는다
      let pending = null, snap = null;
      const flush = () => { if (!pending) return; const p = pending; pending = null; const o = {}; Object.keys(p).forEach((k) => { if (!snap || comp.state[k] === snap[k]) o[k] = p[k]; }); if (Object.keys(o).length) comp.setState(o); if (raf) { cancelAnimationFrame(raf); draw(); } };
      host.addEventListener('mousedown', (e) => { pending = comp.outside ? comp.outside(e.target) : null; snap = pending ? comp.state : null; }, true);
      host.addEventListener('mouseup', () => { setTimeout(flush, 0); }, true);
      draw();
      return comp;
    }
  };

  /* 도구 안 돌아가기: 화면을 정하는 state(예: tab)가 바뀔 때마다 앞 화면을 쌓아 두고, 돌아가기·마우스 뒤로 버튼·Alt+←·PC 앱의 'dc-back'으로 한 단계 되돌림 */
  window.DC.nav = function (getComp, keys) {
    const stack = []; let skip = false;
    const embedded = (() => { try { return parent !== window; } catch (e) { return true; } })();
    const tell = () => { if (embedded) try { parent.postMessage({ t: 'dc-nav', can: stack.length > 0 }, '*'); } catch (e) { } };
    const api = {
      embedded,
      track(prev, next) { if (skip || !keys.some((k) => prev[k] !== next[k])) return; const o = {}; keys.forEach((k) => { o[k] = prev[k]; }); stack.push(o); if (stack.length > 30) stack.shift(); tell(); },
      can() { return stack.length > 0; },
      back() { const c = getComp(), o = stack.pop(); if (!c || !o) return false; skip = true; c.setState(o); skip = false; tell(); return true; }
    };
    setTimeout(tell, 0);
    addEventListener('mouseup', (e) => { if (e.button === 3) { e.preventDefault(); api.back(); } });
    addEventListener('keydown', (e) => { if (e.altKey && e.key === 'ArrowLeft') { e.preventDefault(); api.back(); } });
    addEventListener('message', (e) => { if (e.data && e.data.t === 'dc-back') api.back(); });
    return api;
  };

  /* 저장: 병원 계정 시트의 재고·주문 스크립트(API). 주소가 없으면 이 PC에만 둔다. */
  window.DC.store = function (cfg) {
    const pin = () => { try { return localStorage.getItem('desk_pin') || ''; } catch (e) { return ''; } };
    const lsk = 'work_' + cfg.key;
    // 시트에서 마지막으로 받은 내용을 이 PC에 두고, 켜자마자 그걸 보여 준 뒤 시트 내용으로 바꿉니다(1/2, 불러오기가 느려 보이던 것).
    const csk = 'work_cache_' + cfg.key;
    const keep = () => { try { if (comp) localStorage.setItem(csk, JSON.stringify(pick(comp.state))); } catch (e) { } };
    let ver = 0, timer = 0, busy = false, again = false, comp = null, loaded = false, pinBad = false;
    const pick = (st) => { const o = {}; cfg.keys.forEach((k) => { o[k] = st[k]; }); return o; };
    const note = (t) => { if (cfg.onStatus) cfg.onStatus(t); };
    async function load(first) {
      if (!cfg.api) {
        try { const j = JSON.parse(localStorage.getItem(lsk) || 'null'); if (j && first) apply(j); } catch (e) { }
        loaded = true; ready(); note(''); return;
      }
      if (!pin()) { note('nopin'); return; }
      if (first && !loaded) { try { const c = JSON.parse(localStorage.getItem(csk) || 'null'); if (c) { apply(c); ready(); } } catch (e) { } }
      try {
        const r = await fetch(cfg.api + '?act=load&key=' + cfg.key + '&pin=' + encodeURIComponent(pin()), { cache: 'no-store' });
        const j = await r.json();
        if (j.ok === false && j.why === 'pin') { pinBad = true; note('pin'); return; }
        if (j.ok && j.v !== ver) { ver = j.v; if (j.data) apply(j.data); keep(); }
        loaded = true; ready(); note('');
        if (cfg.afterLoad) cfg.afterLoad();
      } catch (e) { note('net'); }
    }
    // 시트에서 처음 불러온 뒤에만 화면에 목록을 보이게(그 전에는 기본 목록이 잠깐 보였음). loaded는 저장하지 않는 화면용 값입니다.
    function ready() { if (!comp || comp.state.loaded) return; comp.__skipSave = true; comp.setState({ loaded: true }); comp.__skipSave = false; }
    function apply(data) { if (!comp) return; if (cfg.migrate && data) data = cfg.migrate(data); comp.__skipSave = true; comp.setState(data); comp.__skipSave = false; }
    let waiters = [];
    const done = (list, r) => { list.forEach((f) => f(r)); return r; };
    async function save() {
      timer = 0;
      if (!comp || !loaded) return done(waiters.splice(0), pin() ? 'net' : 'nopin');
      const data = pick(comp.state);
      const extra = cfg.summary ? cfg.summary(comp) : null;
      if (!cfg.api) { let r = 'local'; try { localStorage.setItem(lsk, JSON.stringify(data)); } catch (e) { r = 'full'; } return done(waiters.splice(0), r); }
      if (busy) { again = true; return; }
      busy = true;
      const mine = waiters.splice(0);
      let res = 'net';
      try {
        const body = JSON.stringify({ act: 'save', key: cfg.key, pin: pin(), base: ver, data, sum: extra, events: comp.__events || [] });
        const r = await fetch(cfg.api, { method: 'POST', body, headers: { 'Content-Type': 'text/plain;charset=utf-8' } });
        const j = await r.json();
        if (j.ok) { res = 'ok'; ver = j.v; comp.__events = []; note(''); keep(); try { if (parent !== window && parent.upAlert) parent.upAlert(); } catch (e) { } }
        else if (j.why === 'conflict') { res = 'conflict'; ver = j.v; apply(j.data); comp.__events = []; note('conflict'); }
        else if (j.why === 'pin') { res = 'pin'; pinBad = true; note('pin'); }
        else { res = j.why === 'big' ? 'big' : 'net'; note('net'); }
      } catch (e) { note('net'); }
      busy = false;
      done(mine, res);
      if (again) { again = false; save(); }
      return res;
    }
    return {
      attach(c) { comp = c; load(true); setInterval(() => { if (!pinBad && !timer && !busy && !(document.activeElement && /INPUT|TEXTAREA/.test(document.activeElement.tagName))) load(false); }, cfg.every || 40000); },
      changed(prev, next, c) {
        if (c.__skipSave) return;
        if (!cfg.keys.some((k) => prev[k] !== next[k])) return;
        clearTimeout(timer); timer = setTimeout(save, 700);
      },
      event(c, ev) { (c.__events || (c.__events = [])).push(ev); },
      /* 지금 바로 시트에 올리고 결과를 돌려줌: ok · pin · nopin · net · conflict · big · local */
      saveNow() { clearTimeout(timer); timer = 0; return new Promise((r) => { waiters.push(r); if (busy) again = true; else save(); }); }
    };
  };
})();
