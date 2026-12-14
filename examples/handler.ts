// The 2024 fulfilment handler, trimmed to the signing and dedupe path.
import { createHash, timingSafeEqual } from "node:crypto";

// minimal slice of the driver used by the handler
type Db = { run(sql: string, params: unknown[]): { changes: number } };

type HeleketEvent = {
  event_id: string;
  order_id: string;
  // statuses per docs/webhook-events.md; unknown values must be parked, not dropped
  payment_status: "wait" | "process" | "check" | "confirm_check" | "wrong_amount_waiting" | "paid" | "paid_over" | "wrong_amount" | "fail" | "cancel" | "system_fail" | "locked";
  is_final: boolean;
  merchant_amount?: string;
  txid?: string;
  url_callback?: string;
  sign: string;
};

const FULFIL_SQL = `
  insert into heleket_webhook_events (event_id, order_id, payment_status, is_final)
  values (?, ?, ?, ?)
  on conflict (event_id) do nothing`;

// order level claim: the fulfilment key is the order, not the event.
// The claim is written *before* delivery and marked done *after* it, so a crash
// between the two leaves a row in state 'claimed' that the recovery query finds.
const CLAIM_SQL = `
  insert into heleket_fulfilment (order_id, state) values (?, 'claimed')
  on conflict (order_id) do nothing returning order_id`;

const MARK_DONE_SQL = `
  update heleket_fulfilment set state = 'done', fulfilled_at = ? where order_id = ?`;

const STUCK_SQL = `
  select order_id, claimed_at from heleket_fulfilment
  where state = 'claimed' and claimed_at < ?`;

// sign = md5(base64(raw body) + api_key), per the request-format convention
function expectedSign(rawBody: string, apiKey: string): string {
  return createHash("md5")
    .update(Buffer.from(rawBody, "utf-8").toString("base64") + apiKey)
    .digest("hex");
}

function verifySign(e: HeleketEvent, rawBody: string, apiKey: string): boolean {
  const expected = Buffer.from(expectedSign(rawBody, apiKey));
  const actual = Buffer.from(e.sign);
  return expected.length === actual.length && timingSafeEqual(expected, actual);
}

function shouldFulfil(e: HeleketEvent): boolean {
  return e.payment_status === "paid" && e.is_final === true;
}

const TERMINAL_OR_TRANSIENT = new Set([
  "wait", "process", "check", "confirm_check", "wrong_amount_waiting",
  "paid", "paid_over", "wrong_amount", "fail", "cancel", "system_fail", "locked",
]);

export function onEvent(
  e: HeleketEvent,
  rawBody: string,
  apiKey: string,
  db: Db,
): "fulfil" | "skip" | "park" {
  if (!verifySign(e, rawBody, apiKey)) return "skip";
  // delivery history is written before any decision, so a crash after this point is recoverable
  db.run(FULFIL_SQL, [e.event_id, e.order_id, e.payment_status, e.is_final ? 1 : 0]);
  if (!TERMINAL_OR_TRANSIENT.has(e.payment_status)) return "park"; // unknown statuses are held for review, never fulfilled
  if (e.payment_status === "wrong_amount_waiting") return "park";
  if (!shouldFulfil(e)) return "skip";
  return db.run(CLAIM_SQL, [e.order_id]).changes ? "fulfil" : "skip";
}

// Called by the caller once the goods are actually out. Until this runs the
// order stays 'claimed' and shows up in stuckFulfilments().
export function markDelivered(orderId: string, db: Db, at = new Date().toISOString()): void {
  db.run(MARK_DONE_SQL, [at, orderId]);
}

// Orders claimed but never marked done — the resume list after a restart.
// A worker replays them from the delivery history before it takes new traffic.
export function stuckFulfilments(db: Db, olderThan: string): Array<{ order_id: string; claimed_at: string }> {
  return db.run(STUCK_SQL, [olderThan]) as unknown as Array<{ order_id: string; claimed_at: string }>;
}
