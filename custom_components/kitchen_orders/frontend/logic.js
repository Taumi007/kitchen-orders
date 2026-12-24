// Pure functions, tested with node.
export const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
export const newId = () => Array.from(crypto.getRandomValues(new Uint8Array(12)), (b) => b.toString(16).padStart(2, "0")).join("");

/** "# Pizza\nMehl\nKäse" <-> [{name, items}] */
export const toText = (catalog) => catalog.map((c) => [`# ${c.name}`, ...c.items].join("\n")).join("\n\n");
export function fromText(text) {
  const out = [];
  for (const raw of text.split("\n")) {
    const line = raw.trim();
    if (!line) continue;
    if (line.startsWith("#")) out.push({ name: line.replace(/^#+\s*/, ""), items: [] });
    else if (!out.length) throw new Error("Die erste Zeile muss eine Kategorie sein, z. B. „# Pizza“");
    else out.at(-1).items.push(line);
  }
  if (!out.length) throw new Error("Die Liste ist leer");
  if (out.some((c) => !c.name)) throw new Error("Eine Kategorie hat keinen Namen");
  if (new Set(out.map((c) => c.name)).size < out.length) throw new Error("Eine Kategorie kommt doppelt vor");
  const long = out.flatMap((c) => [c.name, ...c.items]).find((n) => n.length > 40);
  if (long) throw new Error(`Höchstens 40 Zeichen: „${long}“`);
  return out;
}

const same = (a, b) => a.cat === b.cat && a.name === b.name;
/** Change the amount of an ingredient in the cart; 0 removes it. */
export function addTo(lines, item, by) {
  const have = lines.find((l) => same(l, item));
  if (!have) return by > 0 ? [...lines, { cat: item.cat, name: item.name, n: by }] : lines;
  return lines.map((l) => (l === have ? { ...l, n: Math.min(99, l.n + by) } : l)).filter((l) => l.n > 0);
}
export const inCart = (lines, item) => lines.find((l) => same(l, item))?.n || 0;
/** What is left in the cart after an order arrived. Empty, unless something was added after a lost answer. */
export const rest = (cart, order) => ({ id: newId(), lines: order.lines.reduce((l, o) => addTo(l, o, -o.n), cart.lines) });
export const OTHER = "Sonstiges";
/** Something that is not in the catalogue */
export function addText(lines, text) {
  const name = text.replace(/\s+/g, " ").trim().slice(0, 40);
  return name ? addTo(lines, { cat: OTHER, name }, 1) : lines;
}
/** Still on its way in open orders */
export const pending = (orders, item) => orders.filter((o) => !o.closed)
  .reduce((s, o) => s + o.lines.reduce((t, l) => t + (same(l, item) ? l.n - l.got : 0), 0), 0);
/** Order of the catalogue, so the ticket follows the way through the store. */
export function sorted(lines, catalog) {
  const cats = catalog.map((c) => c.name), pos = (l) => {
    const c = cats.indexOf(l.cat);
    return c < 0 ? 1e6 : c * 1000 + (catalog[c].items.indexOf(l.name) + 1 || 999);
  };
  return [...lines].sort((a, b) => pos(a) - pos(b));
}
/** Time in the zone of Home Assistant: the server sends local time. */
export const hm = (iso) => iso.slice(11, 16);
export const day = (iso) => `${iso.slice(8, 10)}.${iso.slice(5, 7)}.`;
