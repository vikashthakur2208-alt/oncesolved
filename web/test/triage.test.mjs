import { test } from "node:test";
import assert from "node:assert/strict";
import { CARDS } from "../src/cards.js";
import { classify } from "../src/triage.mjs";

test("spanish repeat triages to RC01 decisively", () => {
  const r = classify(CARDS, "Hola, me cobraron pero sin pedido. El pago aparece en mi tarjeta y no tengo confirmación de pedido.");
  assert.equal(r.rc_id, "RC01"); assert.equal(r.decisive, true); assert.equal(r.language, "es");
});
test("lookalike LA03 triages to its true RC02, not misleading RC01", () => {
  const r = classify(CARDS, "The order is confirmed and exists, but I was charged twice for the same order — a double charge for one order, so this is not a missing order.");
  assert.equal(r.rc_id, "RC02");
});
test("lookalike LA06 (spanish) triages to RC01, not misleading RC02", () => {
  const r = classify(CARDS, "Me cobraron una sola vez pero sin pedido: cobrado una vez pero sin pedido, solo hay un pago y ninguna confirmación de pedido.");
  assert.equal(r.rc_id, "RC01");
});
test("vague ticket gets no decisive signature", () => {
  const r = classify(CARDS, "hello, my package is delayed somehow");
  assert.equal(r.decisive, false);
});
