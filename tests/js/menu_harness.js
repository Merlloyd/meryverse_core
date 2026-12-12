// Minimal fake DOM to run js/menu.js under node; prints a JSON result.
// Covers the focus return after closing a list (mxhAuswahl on <select>, mxhMenu).
const fs = require('fs');

function klassen() {
  return {
    s: new Set(),
    add(c) { this.s.add(c); }, remove(c) { this.s.delete(c); },
    contains(c) { return this.s.has(c); },
    toggle(c, an) { if (an === undefined ? !this.s.has(c) : an) this.s.add(c); else this.s.delete(c); },
  };
}
// Selector subset used by menu.js: comma list of ".a.b" or ":scope > .a.b".
function passt(el, teil) {
  const k = teil.replace(/^:scope\s*>\s*/, '').split('.').filter(Boolean);
  return !!el.classList && k.every(c => el.classList.contains(c));
}
function suchen(wurzel, sel, nurKinder) {
  const teile = sel.split(',').map(s => s.trim());
  const out = [];
  const lauf = (el, tiefe) => el.children.forEach(c => {
    if (teile.some(t => (t.startsWith(':scope') ? tiefe === 0 : !nurKinder) && passt(c, t))) out.push(c);
    lauf(c, tiefe + 1);
  });
  lauf(wurzel, 0);
  return out;
}

const fokusLog = [];
function mk(tag) {
  const el = {
    tag, tagName: String(tag).toUpperCase(), nodeType: 1, children: [], parentNode: null, attrs: {}, listeners: {},
    style: { cssText: '' }, classList: klassen(), _txt: '', innerHTML: '', hidden: false, disabled: false, id: '',
    set className(v) { this.classList.s = new Set(String(v).split(/\s+/).filter(Boolean)); },
    get className() { return [...this.classList.s].join(' '); },
    set textContent(v) { this._txt = v; this.children = []; },
    get textContent() { return this._txt; },
    get firstChild() { return this.children[0]; },
    get isConnected() { for (let p = this; p; p = p.parentNode) if (p === body) return true; return false; },
    get scrollHeight() { return 100; },
    getBoundingClientRect() { return { top: 300, bottom: 336, left: 10, right: 210, width: 200, height: 36 }; },
    setAttribute(k, v) { this.attrs[k] = String(v); },
    getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; },
    hasAttribute(k) { return k in this.attrs; },
    removeAttribute(k) { delete this.attrs[k]; },
    appendChild(c) { if (c.parentNode) c.parentNode.removeChild(c); c.parentNode = this; this.children.push(c); return c; },
    insertBefore(c, ref) {
      if (c.parentNode) c.parentNode.removeChild(c);
      const i = this.children.indexOf(ref); c.parentNode = this;
      if (i < 0) this.children.push(c); else this.children.splice(i, 0, c);
      return c;
    },
    removeChild(c) { this.children = this.children.filter(x => x !== c); c.parentNode = null; return c; },
    replaceChild(n, alt) { const i = this.children.indexOf(alt); this.children[i] = n; n.parentNode = this; alt.parentNode = null; },
    remove() { if (this.parentNode) this.parentNode.removeChild(this); },
    contains(x) { for (let p = x; p; p = p.parentNode) if (p === this) return true; return false; },
    closest(sel) { for (let p = this; p && p.classList; p = p.parentNode) if (passt(p, sel)) return p; return null; },
    matches(sel) { return sel.split(',').some(t => passt(this, t.trim())); },
    querySelectorAll(sel) { return suchen(this, sel, false); },
    querySelector(sel) { return suchen(this, sel, false)[0] || null; },
    focus() { fokusLog.push(this); document.activeElement = this; },
    click() { this.fire('click', {}); },
    addEventListener(t, f) { (this.listeners[t] = this.listeners[t] || []).push(f); },
    removeEventListener(t, f) { this.listeners[t] = (this.listeners[t] || []).filter(x => x !== f); },
    dispatchEvent(ev) { (this.ereignisse = this.ereignisse || []).push(ev.type); this.fire(ev.type, ev); },
    fire(t, ev) {
      const e = Object.assign({ type: t, target: this, defaultPrevented: false,
        preventDefault() { e.defaultPrevented = true; }, stopPropagation() {} }, ev);
      (this.listeners[t] || []).slice().forEach(f => f(e));
      return e;
    },
  };
  return el;
}

const body = mk('body');
const docListener = {};
global.window = global;
global.innerHeight = 800; global.innerWidth = 1200;
global.addEventListener = () => {}; global.removeEventListener = () => {};
global.document = {
  body, activeElement: body, createElement: mk,
  querySelectorAll: () => [],
  addEventListener(t, f) { (docListener[t] = docListener[t] || []).push(f); },
  removeEventListener(t, f) { docListener[t] = (docListener[t] || []).filter(x => x !== f); },
};
function docFire(t, ev) { (docListener[t] || []).slice().forEach(f => f(Object.assign({ type: t, stopPropagation() {}, preventDefault() {} }, ev))); }
let touch = false;
global.matchMedia = () => ({ matches: touch });
global.MutationObserver = class { observe() {} };
global.Event = class { constructor(type) { this.type = type; } };
const timers = [];
global.setTimeout = (f) => { timers.push(f); return timers.length; };
function flush() { while (timers.length) timers.shift()(); }

eval(fs.readFileSync(process.argv[2], 'utf8'));

function auswahl() {
  const sel = mk('select');
  sel.className = 'mxh-input';
  sel.options = ['Rot', 'Grün', 'Blau'].map(t => ({ label: t, textContent: t, disabled: false, hidden: false, parentNode: sel }));
  sel.selectedIndex = 0; sel.labels = []; sel.multiple = false; sel.size = 0;
  body.appendChild(sel);
  mxhAuswahl.aufwerten(sel);
  return sel;
}
function zeilen() {
  const box = body.children.find(c => c.classList.contains('mxh-menu'));
  return box ? box.children.filter(c => c.classList.contains('mxh-menu-item')) : [];
}
function fokusAufAnker(anker, f) { fokusLog.length = 0; f(); return fokusLog.filter(x => x === anker).length; }

const out = {};

// Finger: touchend opens the list; picking a row must not focus the <select>
// (iOS Safari would open its native picker over the field).
touch = true;
let sel = auswahl();
sel.fire('touchstart', { touches: [{ clientX: 5, clientY: 5 }] });
let te = sel.fire('touchend', { changedTouches: [{ clientX: 6, clientY: 5 }] });
flush();
out.touchOffen = mxhMenu.isOpen() && te.defaultPrevented;
out.touchWahlFokus = fokusAufAnker(sel, () => zeilen()[2].fire('click', {}));
out.touchWert = { idx: sel.selectedIndex, ev: sel.ereignisse, zu: !mxhMenu.isOpen(), expanded: sel.attrs['aria-expanded'] };

// Finger + Esc (hardware keyboard): no focus return either
sel.fire('touchstart', { touches: [{ clientX: 5, clientY: 5 }] });
sel.fire('touchend', { changedTouches: [{ clientX: 5, clientY: 5 }] });
flush();
out.touchEscFokus = fokusAufAnker(sel, () => docFire('keydown', { key: 'Escape', target: body }));
out.touchEscZu = !mxhMenu.isOpen();

// Mouse: focus goes back to the <select> after picking
touch = false;
sel = auswahl();
sel.fire('mousedown', { button: 0 });
flush();
out.mausOffen = mxhMenu.isOpen();
out.mausWahlFokus = fokusAufAnker(sel, () => zeilen()[1].fire('click', {}));
out.mausWert = sel.selectedIndex;

// Keyboard: focus goes back to the <select> after picking
sel.fire('keydown', { key: 'Enter' });
flush();
out.tastaturOffen = mxhMenu.isOpen();
out.tastaturWahlFokus = fokusAufAnker(sel, () => zeilen()[0].fire('click', {}));

// mxhMenu.open: default returns focus, fokusZurueck: false does not
const knopf = mk('button'); body.appendChild(knopf);
mxhMenu.open(knopf, [{ label: 'A' }]); flush();
out.menuStandardFokus = fokusAufAnker(knopf, () => mxhMenu.close());
mxhMenu.open(knopf, [{ label: 'A' }], { fokusZurueck: false }); flush();
out.menuOhneFokus = fokusAufAnker(knopf, () => mxhMenu.close());

process.stdout.write(JSON.stringify(out));
