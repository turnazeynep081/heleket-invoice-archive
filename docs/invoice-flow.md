# Invoice flow

Notes from the 2024 integration work, condensed. Terms follow the public
Heleket documentation as read at doc.heleket.hk during the project
(creating-invoice, webhook, payout-statuses pages). This repository is an
independent project; nothing here is an official statement by Heleket.

## Creating an invoice

The staging flow created invoices against the public-style API contract:
a POST with `amount`, `currency`, `order_id`, `url_callback` and merchant
credentials in headers. The dataset in `fixtures/invoices.json`
stores the records kept for the example.

Fields this repository relies on:

| Field | Meaning in this repository |
| --- | --- |
| `uuid` | provider-side invoice identifier, also used as `invoice_id` in webhook payloads |
| `order_id` | merchant-side order reference; the idempotency anchor of the whole flow |
| `amount` | requested amount, e.g. `15.00` `USDT` |
| `payment_status` | lifecycle status of the payment (see below) |
| `is_final` | whether the payment process has finished; finality is not the same as success |
| `txid` | on-chain transaction id; absent for internal/failing outcomes |
| `merchant_amount` | the amount credited to the merchant side after commission |

## order_id reuse

Creating an invoice with an `order_id` that already exists returns the
existing invoice instead of a second one. `order_id` was treated as unique
per merchant and no new invoice was generated for a live order. A matching
behavior is documented for merchant payouts: repeating an
`order_id` there returns the existing payout. The two flows are not
assumed to behave identically beyond that reuse property.

## payment_status lifecycle

Statuses observed/documented for the payment side: `wait`, `process`,
`check`, `paid`, `fail`, `cancel`, `system_fail` (payout pages additionally
list the same set for the payout side; the payout statuses documented there
are `process`, `check`, `paid`, `fail`, `cancel`, `system_fail`).

Rules we encoded in the fulfilment worker:

- `is_final: true` means the process is over, not that it succeeded.
  Success requires `payment_status == "paid"` **and** `is_final: true`.
- `check`/`process` carry `is_final: false`; no fulfilment on them.
- A `fail` can be final (`is_final: true`) with `txid` absent — the chain
  transaction simply dropped. Absence of `txid` alone proves neither
  success nor failure.
- `merchant_amount` of an incoming payment is the credited amount after
  commission; it is a different quantity from the same-named field on the
  payout side, where it is the debited amount including commission.
- The API responses and webhooks distinguish `status` and
  `payment_status` in places; the fixtures in this repository use
  `payment_status` for the payment side and say so explicitly.

## Simulator assumptions

These choices are specific to the dataset in `fixtures/`, kept so
the script is self-contained:

1. Invoice records unify the invoice-create response with later webhook
   fields (`txid`, `merchant_amount` fill in as the payment progresses).
2. `ORD-2503-1310` stays `wait`/`is_final: false` — a stale open
   record kept on purpose to exercise reconciliation of orders that never
   finalize.
3. Amounts, uuids, txids and dates are generated values. They are
   consistent with each other and with the contract above, but they are
   not real transactions of anyone.

See also [webhook-events.md](webhook-events.md) and
[../SCOPE.md](../SCOPE.md).
