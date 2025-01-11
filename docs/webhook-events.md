# Webhook events

How the staging flow received and processed Heleket-style webhooks, and how
the fixtures in `fixtures/webhook-events.ndjson` reproduce it
offline. Terms follow the public documentation pages (webhook,
testing-webhook, resend-webhook, Host-to-Host) as read at doc.heleket.hk
during the project.

## Webhook delivery model

- The provider sends a JSON POST request to the `url_callback` specified
  for the merchant. The body carries `event_id`-style identity, invoice/order
  references, the payment fields (`payment_status`, `is_final`, `txid`,
  `merchant_amount`) and a `sign`.
- The same event can be sent more than once (retry after a missing
  ack, timeouts), and events carrying the same final state can arrive
  concurrently as separate events. Both cases are present in the dataset
  for `ORD-2411-0317`.
- Host-to-Host is the documented alternative channel; the staging
  flow did not need it and it is mentioned here only for completeness.
- The documented resend endpoint re-sends webhooks for finalized
  statuses to the previously specified `url_callback`, subject to the
  documented restrictions.

## Signature

Every event is signed: `sign = md5(base64(json_body) + api_key)`, where
`json_body` is the compactly serialized JSON payload. The script
re-verifies all signatures with the published signing key
(`DEMO_API_KEY` in `examples/replay-events.py`); the fixtures carry
signatures computed over their payloads, which is why the script ends
with `ok 9/9`.

## Processing rules encoded in the replay

1. Verify `sign` first; invalid events are dropped or flagged.
2. Dedupe: skip an event whose `event_id` was already seen, and skip any
   event for an order that is already fulfilled.
3. Fulfil only on `payment_status == "paid"` and `is_final == true`; a
   final `fail` records the outcome and fulfils nothing.
4. Append ledger rows only at fulfilment; keep raw events unchanged so
   a later run can reconstruct the ledger deterministically.

## The dataset

`fixtures/webhook-events.ndjson` — one JSON object per line:

```json
{"event_id": "whe-2411-0317-c3", "delivered_at": "2024-11-17T10:06:47Z", "sign": "13521851a64e39f09b6404eae0c5f3ab", "payload": {"type": "payment", "event_id": "whe-2411-0317-c3", "invoice_id": "1f3a7c2e-8b4d-4e6f-9a01-2c3d4e5f6a70", "order_id": "ORD-2411-0317", "amount": "15.00", "merchant_amount": "14.55", "currency": "USDT", "network": "TRON", "payment_status": "paid", "is_final": true, "txid": "5a3f9c2e71b8d406fa915c3e2b7d08449f61c2ae3d7b50819c4e6f2a13b7d950", "updated_at": "2024-11-17T10:06:47Z"}}
```

Nine events across four orders: a normal progression
(`process` -> `check` -> `paid`), a resend of the same `event_id`, a
concurrent duplicate with a fresh `event_id`, a clean single-event
order, and a final `fail` with `txid` absent. `event_id` values are
simulator identifiers, not provider event ids.

See [invoice-flow.md](invoice-flow.md) for the status semantics.
