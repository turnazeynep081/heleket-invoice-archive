# Changelog

All notable changes to the integration project. Dates are the
dates the work was done on the project (2024-2025); the repository itself
was published later.

## [1.0.0] - 2025-04-18

Final dataset release. The project is retired and this repository keeps
the last known-good state.

- Dataset in `fixtures/`: `fixtures/invoices.json`,
  `fixtures/webhook-events.ndjson`, `fixtures/ledger.csv`.
- Staging logs (2024-2025) under `ARCHIVE/logs/`.
- Project status and usage boundaries documented in `SCOPE.md`.
- README rewritten for the retired state, including the staging
  environment reference.

## [0.5.0] - 2025-03-28

- Merchant payout side exported from the payout worker during the
  retirement work: `payouts/payout-list.json`,
  `payouts/webhook-deliveries.ndjson` and the finance journal
  `payouts/ledger.csv` (kept as-is, with its duplicate booking,
  prematurely closed rows and a fee-explained amount difference).
- Offline reconciliation example `examples/reconcile-payouts.py`
  (standard library only): verifies delivery signatures, dedupes by
  `order_id` and reports each journal discrepancy with a documented rule.
- Payout reconciliation methodology documented in
  `docs/reconciliation.md` (`order_id` as the key, `is_final` semantics,
  `txid` alone proving nothing, `merchant_amount` as the net debit).

## [0.4.0] - 2025-03-20

- Fixed duplicate fulfilment: idempotency key moved from webhook `event_id`
  to order level, so a second event with an already-finalized `paid`
  status no longer delivers the item twice. Motivated by the concurrent
  duplicate delivery on `ORD-2411-0317` (see `ARCHIVE/logs/`).
- Staging environment scheduled for retirement; the dataset was exported
  into `fixtures/`.

## [0.3.0] - 2024-12-10

- Added ledger reconciliation: the replay compares its computed fulfilment
  ledger against `fixtures/ledger.csv` and reports a PASS/FAIL verdict.
- Added the merged service log of the staging environment.

## [0.2.0] - 2024-11-20

- Webhook fixtures with `md5(base64(json) + api_key)` signatures and
  duplicate events.
- Offline script `examples/replay-events.py` (standard library
  only): signature verification, dedupe, fulfilment ledger output.

## [0.1.0] - 2024-10-05

- Initial notes on the invoice creation flow, `order_id` reuse and the
  payment status lifecycle, taken during the integration work.
- Staging configuration template (`ARCHIVE/.env.example`).
