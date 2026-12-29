// Kitchen Orders – panel for Home Assistant.
import { STYLE } from "./style.js";
import { addText, addTo, day, esc, fromText, hm, inCart, newId, pending, rest, sorted, toText } from "./logic.js";

const VERSION = decodeURIComponent(new URL(".", import.meta.url).pathname.split("/").filter(Boolean).pop() || "");
const CART = "kitchen-orders-cart";
const ICONS = {
  menu: "M3 6h18M3 12h18M3 18h18", minus: "M5 12h14", plus: "M12 5v14M5 12h14", check: "M5 13l4 4L19 7", x: "M6 6l12 12M18 6L6 18",
  warn: "M12 3L2 20h20zM12 10v4M12 17v.1", clock: "M12 7v5l3 2M12 3a9 9 0 100 18 9 9 0 000-18",
};
const I = (n) => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ICONS[n]}"/></svg>`;
const emptyCart = () => ({ id: newId(), lines: [] });

class KitchenOrdersPanel extends HTMLElement {
  constructor() {
    super();
    this.root = this.attachShadow({ mode: "open" });
    this.root.innerHTML = `<style>${STYLE}</style><div id="app"><header></header><div id="bar"></div><main></main></div><div id="to" role="status"></div>`;
    this.tab = "o";
    this.cat = 0;
    this.orders = [];
    // the cart survives a reload of the page
    try { this.cart = { ...emptyCart(), ...JSON.parse(localStorage.getItem(CART)) }; } catch { this.cart = emptyCart(); }
    this.root.addEventListener("click", (e) => this.onClick(e));
    this.root.addEventListener("input", (e) => this.onInput(e));
    this.root.addEventListener("keydown", (e) => { if (e.key === "Enter" && e.target.id === "other") ACTIONS.other(this); });
    this.root.addEventListener("pointerdown", () => { this._down = true; });
    // a redraw between finger down and up would swallow the tap
    this._up = () => setTimeout(() => { this._down = false; if (this._late) this.softDraw(); }, 60);
    this.root.addEventListener("focusout", () => setTimeout(() => { if (this._late) this.softDraw(); }, 60));
  }
  $(q) { return this.root.querySelector(q); }

  // ------------------------------------------------------------------ Home Assistant
  set hass(hass) {
    const before = this._hass;
    this._hass = hass;
    if (this.isConnected) this.connect();
    if (before && before.connected !== hass.connected) this.bar();
  }
  set panel(p) { this.title_ = p?.config?.title; }
  set narrow(v) { if (v !== this._narrow) { this._narrow = v; this.header(); } }
  get admin() { return !!this._hass?.user?.is_admin; }
  connectedCallback() {
    for (const e of ["pointerup", "pointercancel"]) window.addEventListener(e, this._up);
    if (this._hass) this.connect();
  }
  disconnectedCallback() {
    for (const e of ["pointerup", "pointercancel"]) window.removeEventListener(e, this._up);
    this._sub?.then((u) => u()).catch(() => {});
    this._sub = null;
  }
  connect() {
    if (this._sub) return;
    this._sub = this._hass.connection.subscribeMessage((e) => this.receive(e), { type: "kitchen_orders/subscribe" });
    this._sub.catch((e) => { this._sub = null; this.$("main").innerHTML = `<div class="card">Laden fehlgeschlagen: ${esc(e.message || e.code)}</div>`; });
  }
  ws(type, data = {}) { return this._hass.connection.sendMessagePromise({ type: "kitchen_orders/" + type, ...data }); }
  /** Send a change; problems are shown. */
  async run(type, data) {
    try { await this.ws(type, data); return true; } catch (e) { this.toast(e.message || "Nicht gespeichert – bitte nochmal versuchen"); this.draw(); return false; }
  }
  receive(e) {
    if (e.version && e.version !== VERSION) this.outdated = true;
    if (e.config) this.config = e.config;
    if (e.orders) {
      this.orders = e.orders;
      const sent = this.orders.find((o) => o.id === this.cart.id); // also if the answer was lost
      if (sent) this.setCart(rest(this.cart, sent));
    }
    this.softDraw();
  }

  // ------------------------------------------------------------------ cart
  setCart(cart) {
    this.cart = cart;
    try { localStorage.setItem(CART, JSON.stringify(cart)); } catch { /* private mode */ }
  }
  change(item, by) {
    if (this.sending) return;
    this.setCart({ ...this.cart, lines: addTo(this.cart.lines, item, by) });
    this.draw();
  }
  addOther() {
    this.setCart({ ...this.cart, lines: addText(this.cart.lines, this.other || "") });
    this.other = "";
  }
  async send() {
    if (this.sending) return;
    this.addOther(); // typed, but not added yet
    const { id, lines } = this.cart;
    if (!lines.length) return;
    this.sending = true;
    this.draw();
    let timer;
    try {
      const late = new Promise((_, no) => { timer = setTimeout(() => no(new Error("Keine Antwort – bitte nochmal auf Bestellen tippen")), 10000); });
      const order = await Promise.race([this.ws("order", { order_id: id, lines: sorted(lines, this.config.catalog) }), late]);
      if (this.cart.id === id) this.setCart(rest(this.cart, order));
      this.toast(`Bon ${order.no} bestellt`);
    } catch (e) { this.toast(e.message || "Nicht gesendet – bitte nochmal versuchen"); }
    clearTimeout(timer);
    this.sending = false;
    this.draw();
  }

  // ------------------------------------------------------------------ drawing
  toast(text, undo) {
    clearTimeout(this._toT);
    this._undo = undo;
    this.$("#to").innerHTML = `<span class="g">${esc(text)}</span>${undo ? '<button data-a="undo">Rückgängig</button>' : ""}`;
    this._toT = setTimeout(() => { this.$("#to").innerHTML = ""; }, undo ? 8000 : 5000);
  }
  /** Update from outside: never while tapping or typing. Settings are a form and stay as they are. */
  softDraw() {
    this._late = this._down || /INPUT|TEXTAREA|SELECT/.test(this.root.activeElement?.tagName);
    if (!this._late && !(this.tab === "s" && this.$("#cat"))) this.draw();
  }
  header() {
    const tabs = [["o", "Bestellen"], ["d", this.config?.check === false ? "Verlauf" : "Erledigt"], ...(this.admin ? [["s", "Einstellungen"]] : [])];
    this.$("header").innerHTML = `${this._narrow ? `<button class="ib" data-a="menu" aria-label="Menü">${I("menu")}</button>` : ""}<h1>${esc(this.title_)}</h1><nav>${tabs.map(([k, t]) => `<button data-a="tab" data-v="${k}" class="${this.tab === k ? "on" : ""}">${t}</button>`).join("")}</nav>`;
  }
  bar() {
    this.$("#bar").innerHTML = this._hass?.connected === false ? `<div class="bar">${I("warn")}Keine Verbindung zu Home Assistant</div>`
      : this.outdated ? '<div class="bar i"><span class="g">Eine neue Version ist da.</span><button class="b p" style="flex:none" data-a="reload">Neu laden</button></div>' : "";
  }
  draw() {
    if (!this.config) return;
    this._late = false;
    const main = this.$("main"), scroll = [".tiles", ".r"].map((q) => this.$(q)?.scrollTop || 0), top = main.scrollTop;
    this.header();
    this.bar();
    main.className = this.tab;
    main.innerHTML = this.tab === "o" ? this.viewOrder() : this.tab === "d" ? this.viewDone() : this.viewSettings();
    [".tiles", ".r"].forEach((q, i) => { const e = this.$(q); if (e) e.scrollTop = scroll[i]; });
    main.scrollTop = top;
  }
  viewOrder() {
    const { catalog } = this.config, { lines } = this.cart;
    // an order the cellar does not know about must not be overlooked
    const open = this.orders.filter((o) => !o.closed).sort((a, b) => (b.out.state === "error") - (a.out.state === "error"));
    this.cat = Math.min(this.cat, catalog.length - 1);
    const cur = catalog[this.cat], sum = (c) => lines.filter((l) => l.cat === c.name).length;
    const tile = (name, i) => {
      const item = { cat: cur.name, name }, n = inCart(lines, item), p = pending(open, item);
      return `<button class="t ${n ? "on" : ""}" lang="de" data-a="add" data-v="${i}">${esc(name)}${n ? `<em>${n}</em>` : ""}${p ? `<small>${p} unterwegs</small>` : ""}</button>`;
    };
    return `<div class="l"><div class="cats">${catalog.map((c, i) => `<button data-a="cat" data-v="${i}" class="${i === this.cat ? "on" : ""}">${esc(c.name)}${sum(c) ? `<i>${sum(c)}</i>` : ""}</button>`).join("")}</div>
<div class="tiles">${cur.items.map(tile).join("")}</div></div>
<div class="r"><section class="card cart"><h2>Neue Bestellung</h2>
${lines.length ? lines.map((l, i) => `<div class="ln"><span class="g">${esc(l.name)}</span><button class="sq" data-a="step" data-v="-1" data-i="${i}" aria-label="Weniger ${esc(l.name)}">${I(l.n > 1 ? "minus" : "x")}</button><span class="n">${l.n}</span><button class="sq" data-a="step" data-v="1" data-i="${i}" aria-label="Mehr ${esc(l.name)}">${I("plus")}</button></div>`).join("") : '<p class="mut">Zutaten links antippen.</p>'}
<div class="sticky"><div class="row"><input id="other" class="g" maxlength="40" placeholder="Andere Zutat" aria-label="Andere Zutat" value="${esc(this.other)}" ${this.sending ? "disabled" : ""}><button class="sq" data-a="other" aria-label="Andere Zutat hinzufügen" ${this.sending ? "disabled" : ""}>${I("plus")}</button></div>
<div class="act"><button class="b" style="flex:0 1 auto" data-a="clear" ${this.sending || !lines.length ? "disabled" : ""}>Leeren</button><button class="b p" id="send" data-a="send" ${this.sending || (!lines.length && !this.other?.trim()) ? "disabled" : ""}>${this.sending ? "Wird gesendet …" : "Bestellen"}</button></div></div></section>
${open.map((o) => this.openCard(o)).join("")}${this.config.check ? "" : this.recent()}</div>`;
  }
  done() { return this.orders.filter((o) => o.closed).sort((a, b) => (a.closed < b.closed ? 1 : -1)); }
  /** Without the check: the last orders, to see that the ticket is down there */
  recent() {
    const last = this.done().filter((o) => o.checked === false && o.out.state === "ok").slice(0, 3);
    return last.length ? `<section class="card"><h2>Zuletzt bestellt</h2>${last.map((o) => `<div class="ln"><p class="g"><b>Bon ${o.no}</b> <span class="mut">${hm(o.at)}</span><br>${o.lines.map((l) => `${l.n}× ${esc(l.name)}`).join(", ")}</p></div>`).join("")}</section>` : "";
  }
  openCard(o) {
    const missing = o.lines.some((l) => l.got < l.n), some = o.lines.some((l) => l.got > 0);
    const out = { sending: `<div class="st">${I("clock")}Bon wird gesendet …</div>`, ok: `<div class="st">${I("check")}Bon ist im Keller</div>`,
      error: `<div class="st error" role="alert">${I("warn")}<span class="g"><b>Keller hat keinen Bon!</b><br>${esc(o.out.error)}</span><button class="b" data-a="reprint">Nochmal</button></div>` }[o.out.state];
    return `<section class="card" data-id="${esc(o.id)}"><h2>Bon ${o.no}<span>${hm(o.at)}${o.ref ? ` · Rest von Bon ${o.ref}` : ""}</span></h2>${out}
${this.config.check ? this.checks(o, missing, some) : `<p>${o.lines.map((l) => `${l.n}× ${esc(l.name)}`).join(", ")}</p>${o.out.state === "error" ? '<div class="act"><button class="b w" data-a="close">Ausblenden</button></div>' : ""}`}</section>`;
  }
  checks(o, missing, some) {
    return `${o.lines.map((l, i) => `<div class="ln"><button class="ck ${l.got === l.n ? "ok" : ""}" data-a="tick" data-i="${i}" aria-pressed="${l.got === l.n}"><u>${I("check")}</u><span>${l.n}× ${esc(l.name)}${l.got && l.got < l.n ? `<small>nur ${l.got} von ${l.n} da</small>` : ""}</span></button>${l.n > 1 && l.got ? `<button class="sq" data-a="less" data-i="${i}" aria-label="Eins weniger gekommen: ${esc(l.name)}">−1</button>` : ""}</div>`).join("")}
<div class="act">${missing ? `<button class="b ok w" data-a="all">${I("check")}Alles da</button>${some ? '<button class="b p w" data-a="rest">Fehlendes nachbestellen</button>' : ""}<button class="b w" data-a="close">Abschließen, Rest nicht nötig</button>` : `<button class="b ok w" data-a="close">${I("check")}Fertig</button>`}</div>`;
  }
  viewDone() {
    const done = this.done();
    const line = (o, l) => (o.checked !== false && l.got < l.n ? `<span class="miss">${l.n}× ${esc(l.name)} (${l.n - l.got} gefehlt)</span>` : `${l.n}× ${esc(l.name)}`);
    return `<div class="se">${done.map((o) => `<section class="card row" data-id="${esc(o.id)}"><div class="g"><h2>Bon ${o.no}<span>${day(o.at)} ${hm(o.at)}${o.checked === false ? "" : ` bis ${hm(o.closed)}`}${o.ref ? ` · Rest von Bon ${o.ref}` : ""}</span></h2>
<p>${o.lines.map((l) => line(o, l)).join(", ")}${o.checked === false && o.out.state !== "ok" ? '<br><span class="miss">Der Bon kam nicht im Keller an</span>' : ""}</p></div>${this.config.check ? '<button class="b" style="flex:none" data-a="reopen">Wieder öffnen</button>' : ""}</section>`).join("") || '<div class="card mut">Noch nichts abgeschlossen. Bestellungen bleiben hier 7 Tage sichtbar.</div>'}</div>`;
  }
  viewSettings() {
    const c = this.config, phones = Object.keys(this._hass.services?.notify || {}).filter((k) => k.startsWith("mobile_app_"));
    if (c.notify && !phones.includes(c.notify)) phones.push(c.notify);
    return `<div class="se"><section class="card"><h2>Wohin geht der Bon?</h2>
<label for="notify">Nachricht aufs Handy</label><select id="notify"><option value="">Aus</option>${phones.sort().map((p) => `<option value="${esc(p)}" ${p === c.notify ? "selected" : ""}>${esc(p.replace("mobile_app_", "").replaceAll("_", " "))}</option>`).join("")}</select>
<label for="host">Bondrucker im Netzwerk (IP-Adresse, leer = aus)</label><div class="row"><input id="host" class="g" placeholder="z. B. 192.168.1.50" autocapitalize="off" autocorrect="off" value="${esc(c.host)}"><input id="port" type="number" aria-label="Port" style="width:110px" value="${c.port}"></div>
<p class="mut">Epson TM-T88V oder ein anderer ESC/POS-Drucker mit 80-mm-Papier, Port 9100. Sind Handy und Drucker eingestellt, geht der Bon an beide.</p>
<div class="act"><button class="b" data-a="test">Speichern und Testbon senden</button></div></section>
<section class="card"><h2>Kontrolle in der Küche</h2><label class="row"><input type="checkbox" id="check" ${c.check ? "checked" : ""}><span class="g">Küche hakt ab, was mit dem Lift gekommen ist</span></label>
<p class="mut">Ausgeschaltet ist eine Bestellung erledigt, sobald der Bon gesendet ist. Fehlgeschlagene Bons werden trotzdem angezeigt.</p></section>
<section class="card"><h2>Zutaten</h2><p class="mut">Eine Zutat pro Zeile. Eine Zeile mit # beginnt eine neue Kategorie. Die Reihenfolge gilt auch für den Bon.</p>
<textarea id="cat" spellcheck="false" aria-label="Zutaten">${esc(toText(c.catalog))}</textarea></section>
<div class="act"><button class="b p" data-a="save">Speichern</button></div></div>`;
  }
  async save() {
    try {
      const config = { rev: this.config.rev, catalog: fromText(this.$("#cat").value), notify: this.$("#notify").value, host: this.$("#host").value.trim(), port: Number(this.$("#port").value) || 9100, check: this.$("#check").checked };
      await this.ws("config", { config });
      return true;
    } catch (e) { this.toast(e.message || "Nicht gespeichert"); return false; }
  }

  // ------------------------------------------------------------------ events
  onInput(e) {
    if (e.target.id !== "other") return;
    this.other = e.target.value; // no redraw: the keyboard would close
    this.$("#send").disabled = !this.cart.lines.length && !this.other.trim();
  }
  onClick(e) {
    const b = e.target.closest("[data-a]");
    if (!b || b.disabled) return;
    const id = b.closest("[data-id]")?.dataset.id;
    ACTIONS[b.dataset.a]?.(this, b.dataset.v, Number(b.dataset.i), id && this.orders.find((o) => o.id === id));
  }
}

async function close(p, o, extra, text) {
  if (o._busy) return;
  o._busy = true;
  if (await p.run("close", { order_id: o.id, ...extra })) {
    // no undo after reordering: the new ticket is already in the cellar
    p.toast(text, extra.reorder ? null : async () => {
      if (!(await p.run("reopen", { order_id: o.id }))) return;
      if (extra.complete) o.lines.forEach((l, i) => { if (l.got < l.n) p.run("receive", { order_id: o.id, line: i, got: l.got }); });
    });
  } else o._busy = false;
}
function got(p, o, i, n) {
  o.lines[i].got = n; // show at once
  p.draw();
  p.run("receive", { order_id: o.id, line: i, got: n });
}
const ACTIONS = {
  menu(p) { p.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true })); },
  reload() { location.reload(); },
  tab(p, v) { p.tab = v; p.draw(); p.$("main").scrollTop = 0; },
  cat(p, v) { p.cat = +v; p.draw(); p.$(".tiles").scrollTop = 0; },
  add(p, v) { const c = p.config.catalog[p.cat]; p.change({ cat: c.name, name: c.items[+v] }, 1); },
  step(p, v, i) { p.change(p.cart.lines[i], +v); },
  clear(p) { const old = p.cart; p.setCart(emptyCart()); p.draw(); p.toast("Bestellung geleert", () => { p.setCart(old); p.draw(); }); },
  other(p) { p.addOther(); p.draw(); p.$("#other").focus(); },
  send(p) { p.send(); },
  tick(p, _, i, o) { const l = o.lines[i]; got(p, o, i, l.got === l.n ? 0 : l.n); },
  less(p, _, i, o) { got(p, o, i, o.lines[i].got - 1); },
  all(p, _, i, o) { close(p, o, { complete: true }, `Bon ${o.no} ist fertig`); },
  rest(p, _, i, o) { close(p, o, { reorder: newId() }, "Fehlendes ist nachbestellt"); },
  close(p, _, i, o) { close(p, o, {}, `Bon ${o.no} ist abgeschlossen`); },
  reopen(p, _, i, o) { p.run("reopen", { order_id: o.id }); },
  reprint(p, _, i, o) { p.run("reprint", { order_id: o.id }); },
  undo(p) { const u = p._undo; p._undo = null; p.$("#to").innerHTML = ""; u?.(); },
  async save(p) { if (await p.save()) { p.toast("Gespeichert"); p.draw(); } },
  async test(p) {
    if (!(await p.save())) return;
    p.draw();
    p.toast("Testbon wird gesendet …");
    if (await p.run("test")) p.toast("Testbon ist draußen");
  },
};

if (!customElements.get("kitchen-orders-panel")) customElements.define("kitchen-orders-panel", KitchenOrdersPanel);
