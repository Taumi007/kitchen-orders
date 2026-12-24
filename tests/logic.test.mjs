import test from "node:test";
import assert from "node:assert/strict";
import { addText, addTo, esc, fromText, inCart, pending, rest, sorted, toText } from "../custom_components/kitchen_orders/frontend/logic.js";

const A = { cat: "A", name: "x" }, B = { cat: "B", name: "x" };

test("catalogue text", () => {
  const cat = [{ name: "Pizza", items: ["Mehl", "Käse"] }, { name: "Leer", items: [] }];
  assert.deepEqual(fromText(toText(cat)), cat);
  assert.throws(() => fromText("Mehl"), /Kategorie/);
  assert.throws(() => fromText(" \n"), /leer/);
  assert.throws(() => fromText("# A\n#A"), /doppelt/);
  assert.throws(() => fromText("# A\n" + "x".repeat(41)), /40/);
});
test("cart", () => {
  let l = addTo(addTo(addTo([], A, 1), A, 1), B, 1);
  assert.equal(inCart(l, A), 2);
  assert.equal(inCart(l, B), 1); // same name, other category
  l = addTo(l, B, -1);
  assert.deepEqual(l, [{ ...A, n: 2 }]);
  assert.deepEqual(addTo(l, B, -1), l);
  assert.deepEqual(addText([], "  1 Kiste   Bier "), [{ cat: "Sonstiges", name: "1 Kiste Bier", n: 1 }]);
  assert.deepEqual(addText([], "  "), []);
});
test("rest after a lost answer", () => {
  const order = { lines: [{ ...A, n: 2, got: 0 }] };
  assert.deepEqual(rest({ id: "1", lines: [{ ...A, n: 2 }] }, order).lines, []);
  const r = rest({ id: "1", lines: [{ ...A, n: 3 }, { ...B, n: 1 }] }, order);
  assert.deepEqual(r.lines, [{ ...A, n: 1 }, { ...B, n: 1 }]);
  assert.notEqual(r.id, "1");
});
test("pending and order", () => {
  const o = { closed: null, lines: [{ ...A, n: 3, got: 1 }] };
  assert.equal(pending([o, { ...o, closed: "x" }], A), 2);
  const cat = [{ name: "A", items: ["y", "x"] }, { name: "B", items: ["x"] }];
  assert.deepEqual(sorted([B, A, { cat: "Z", name: "?" }, { cat: "A", name: "y" }], cat).map((l) => l.cat + l.name), ["Ay", "Ax", "Bx", "Z?"]);
});
test("esc", () => assert.equal(esc('<a "'), "&#60;a &#34;"));
