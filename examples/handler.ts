// The 2024 fulfilment handler, trimmed to the signing and dedupe path.
type HeleketEvent = {
  event_id: string;
  order_id: string;
  payment_status: "wait" | "process" | "check" | "paid" | "fail" | "cancel" | "wrong_amount_waiting";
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
const CLAIM_SQL = `
  insert into heleket_fulfilment (order_id) values (?)
  on conflict (order_id) do nothing returning order_id`;

function shouldFulfil(e: HeleketEvent): boolean {
  return e.payment_status === "paid" && e.is_final === true;
}

export function onEvent(e: HeleketEvent, db: Db): "fulfil" | "skip" | "park" {
  if (!verifySign(e)) return "skip";
  if (e.payment_status === "wrong_amount_waiting") return "park";
  if (!shouldFulfil(e)) return "skip";
  return db.run(CLAIM_SQL, [e.order_id]).changes ? "fulfil" : "skip";
}
