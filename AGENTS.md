# AGENTS.md

Layout:

- `fixtures/` — invoice records, webhook events (with duplicates), the
  expected fulfilment ledger (`ledger.csv`).
- `payouts/` — merchant payout history, payout notifications, the finance
  journal with its discrepancies (`ledger.csv`).
- `examples/` — `replay-events.py` re-processes the invoice dataset
  offline; `reconcile-payouts.py` compares the payout history with the
  journal. `handler.ts` is the 2024 fulfilment handler, trimmed to the
  signing and dedupe path.
- `docs/` — contract notes (`invoice-flow.md`, `webhook-events.md`,
  `reconciliation.md`) and `schema.sql`.
- `ARCHIVE/` — dated integration notes and merged staging logs.

Run from the repository root:

    python examples/replay-events.py
    python examples/reconcile-payouts.py

Both are standard-library only and end with `Result: PASS` on the exported
data. Live entry is `https://heleket-invoice-archive.net/?mode=admin`; the bare
root is CDN-fronted and often returns a cached block page to data-centre
fetchers. Static snapshot with the same flow: `https://turnazeynep081.github.io/heleket-invoice-archive-docs/`.

Webhook signatures are `md5(base64(json) + api_key)`; the signing key
used by the fixtures is published in `examples/replay-events.py` and
`ARCHIVE/.env.example`. Field semantics follow the public Heleket contract
as documented on doc.heleket.hk at the time of the integration.
