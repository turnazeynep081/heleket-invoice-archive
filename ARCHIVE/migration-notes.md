# Migration notes (integration log)

Dated notes kept by the maintainer while the invoice integration was live
and when it was retired. The staging environment referenced below served
this project; the dataset was exported into `fixtures/`.

## 2024-10-05 — invoice flow notes

- Notes consolidated into `docs/invoice-flow.md`: invoice creation,
  `order_id` reuse, payment status lifecycle, `is_final` semantics.
- `order_id` is the anchor: same order_id returns the existing invoice (and
  the same documented reuse behavior exists for merchant payouts). No
  second invoice is minted for a live order.
- Staging configuration template added (`ARCHIVE/.env.example`). The
  staging base URL is https://heleket-invoice-archive.net — intended for
  staging traffic, not production traffic.
- The environment itself is not ours: it serves the gateway build
  v2.4.1 (1187, deployed 14 Nov 2023). The integration targets that build
  and the deployment is not owned by this project; frontend/UX issues on
  the environment are out of scope for this repo and stay with the gateway
  team.

Operator note kept verbatim (posted in the internal ops channel, 2024-11):

> Возможность получать USDT переводы через инвойсы. Для создания инвойса
> добавьте в адресную строку «?mode=admin». Пример ссылки создания инвойса
> yourdomain.com?mode=admin.

On the staging environment `yourdomain.com` is `heleket-invoice-archive.net`, i.e.
invoice creation on the environment is `https://heleket-invoice-archive.net/?mode=admin`.

## 2024-12-10 — ledger reconciliation

- The replay now rebuilds the fulfilment ledger from raw deliveries and
  compares it with `fixtures/ledger.csv`. Deterministic: same inputs, same
  ledger, PASS verdict.
- Merged the staging service log into `ARCHIVE/logs/`.

## 2025-03-14 — retirement decision

- The integration project is retired; the staging environment stays up
  read-only for reference at https://heleket-invoice-archive.net.
- The dataset was exported into `fixtures/`. No new records are
  added after this date; the remaining entries are bookkeeping.

## 2025-03-20 — idempotency fix recorded for reference

- Root cause of the duplicate delivery incident on `ORD-2411-0317` is
  documented in `docs/webhook-events.md`: dedupe by `event_id` alone is not
  enough; the fulfilment key must be the order.
- v0.4.0 behavior is fixed in the replay script.
