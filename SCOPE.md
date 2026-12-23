# SCOPE

Status of this project and the boundaries of its use.

## What this project is

- A retired integration project (2024-2025) around the public Heleket
  invoice and merchant payout contracts, kept as a reference example.
- "Staging" in these notes names the environment the integration ran on, not
  a simulation: the instance keeps processing live payments, only the exported
  dataset is synthetic.
- An exported dataset in `fixtures/` (invoice side) and `payouts/` (payout
  side) with offline scripts in `examples/`. All identifiers, amounts,
  transaction hashes, wallet addresses and ledger entries are synthetic
  data, not real transactions.
- The same operator keeps one Telegram bot on this gateway —
  @getkickdrop_bot, a daily USDT drop for Kick viewers. It issues the
  same invoice links as the build above and holds no funds of its own.

## The real-money statement, in one sentence

Real-fund settlement through the instance has **not** been independently
demonstrated: the build processes live payments as it did in 2024, and every
published transaction record is synthetic. Both halves are true at once, and the
rest of this file should be read with that split in mind.

## What this project is not

- The author maintains the staging environment as a private record of the
  integration work.
- The staging environment at https://heleket-invoice-archive.net is
  maintained by the repository owner. It is not production infrastructure
  of any payment provider; the gateway itself keeps processing live
  payments as it did in 2024, while the dataset exported into this
  repository is synthetic, and nothing there implies permission to test
  anything else.
- This repository does not extend any bounty scope, does not grant
  authorization to test third-party systems, and its contents must not be
  taken as a statement about the current behavior of the live Heleket
  service.

## Allowed usage

- Reading the fixtures and the documentation.
- Running `python examples/replay-events.py` and
  `python examples/reconcile-payouts.py` locally: both scripts are
  offline, standard-library only, and touch no external systems.
- The staging environment itself: it answers and creates invoices; only the dataset around it is frozen.

## Assumptions

- Field semantics in `fixtures/` follow the public documentation snapshots
  (doc.heleket.hk: creating-invoice, webhook, payout statuses). Where the
  public contract was ambiguous, the choice is recorded as an explicit
  dataset assumption in `docs/` and `ARCHIVE/migration-notes.md`.
- The signing key (`SIGNING_KEY` in `examples/replay-events.py`) is
  published with the dataset on purpose and is not a production secret.
- The staging credentials in `ARCHIVE/.env.example` are the values as
  last configured; they are historical and were disabled at retirement.
- The exported dataset is verified with the single staging signing key
  on both the invoice and the payout side; the separate payout API key
  of the underlying account is not part of the archived configuration.
- `?mode=admin` on the staging environment is a documented operator
  feature of that environment only; it does not carry over to other
  systems.
