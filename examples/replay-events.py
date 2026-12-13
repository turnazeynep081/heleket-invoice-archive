#!/usr/bin/env python3
"""Offline processing of the exported Heleket invoice webhook fixtures.

Reads the dataset in ``fixtures/`` and re-processes the flow that the old
staging environment produced between 2024 and 2025:

    invoice -> webhook events (with duplicates) -> fulfilment ledger

The script uses only the standard library and touches nothing outside the
repository: it does not call the Heleket API and does not write any file.
A run is deterministic and ends with ``Result: PASS`` on this dataset
(see SCOPE.md for the status of this project).

Usage:
    python examples/replay-events.py
"""

from __future__ import annotations

import base64
import csv
import hashlib
import hmac
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = REPO_ROOT / "fixtures"

# Signing key for the fixtures only. It is published together
# with the dataset on purpose and is not a production secret.
SIGNING_KEY = "b41d8f6c2a97e3501d4f8c6b3e09a752"

FINAL_PAID_STATUS = "paid"


def canonical_json(payload: dict) -> str:
    """Serialize a webhook payload the way the signing scheme expects."""
    return json.dumps(payload, separators=(",", ":"), ensure_ascii=False)


def expected_sign(payload: dict) -> str:
    """Heleket-style webhook signature: md5(base64(json) + api_key)."""
    encoded = base64.b64encode(canonical_json(payload).encode("utf-8")).decode("ascii")
    return hashlib.md5((encoded + SIGNING_KEY).encode("utf-8")).hexdigest()


def load_invoices() -> list[dict]:
    with (FIXTURES / "invoices.json").open("r", encoding="utf-8") as fh:
        return json.load(fh)


def load_webhooks() -> list[dict]:
    events = []
    with (FIXTURES / "webhook-events.ndjson").open("r", encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, start=1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            events.append(json.loads(line))
    return events


def fmt(value) -> str:
    return "-" if value in (None, "") else str(value)


def main() -> int:
    invoices = load_invoices()
    deliveries = load_webhooks()

    print("Invoice Replay - offline replay of the archived webhook fixtures")
    print(f"Input: {len(invoices)} invoices, {len(deliveries)} webhook deliveries")
    print()

    # verify every delivery signature
    print("Signature verification")
    bad_signs = 0
    for delivery in deliveries:
        ok = hmac.compare_digest(delivery.get("sign") or "", expected_sign(delivery["payload"]))
        if not ok:
            bad_signs += 1
            print(f"    FAIL {delivery['event_id']} signature mismatch")
    print(f"    ok {len(deliveries) - bad_signs}/{len(deliveries)} deliveries carry "
          f"md5(base64(json) + signing key) signatures")
    print()

    # process deliveries: dedupe by event_id, fulfil once per order
    print("Delivery processing")
    seen_event_ids: set[str] = set()
    fulfilled_orders: dict[str, dict] = {}
    paid_deliveries_per_order: dict[str, int] = {}
    ledger: list[dict] = []

    for delivery in deliveries:
        payload = delivery["payload"]
        order_id = payload["order_id"]
        status = payload["payment_status"]
        is_final = bool(payload["is_final"])
        event_id = delivery["event_id"]

        if not hmac.compare_digest(delivery.get("sign") or "", expected_sign(payload)):
            print(f"    {order_id}  event {event_id}  -> skipped: invalid signature")
            continue

        if payload["payment_status"] == FINAL_PAID_STATUS and is_final:
            paid_deliveries_per_order[order_id] = paid_deliveries_per_order.get(order_id, 0) + 1

        reason = None
        if event_id in seen_event_ids:
            reason = "duplicate delivery (same event_id, resend)"
        elif order_id in fulfilled_orders:
            reason = "duplicate delivery (order already fulfilled)"
        seen_event_ids.add(event_id)

        state = f"{status} is_final={str(is_final).lower()}"
        if reason:
            print(f"    {order_id}  {state:<26} event {event_id}  -> skipped: {reason}")
            continue

        if payload["payment_status"] == FINAL_PAID_STATUS and is_final:
            fulfilled_orders[order_id] = delivery
            ledger.append({
                "ts": delivery["delivered_at"],
                "order_id": order_id,
                "invoice_uuid": payload["invoice_id"],
                "event_id": event_id,
                "action": "deliver",
                "txid": payload.get("txid"),
                "merchant_amount": payload.get("merchant_amount"),
                "currency": payload.get("currency"),
                "note": "delivered by webhook",
            })
            print(f"    {order_id}  {state:<26} event {event_id}  -> fulfilled")
        else:
            print(f"    {order_id}  {state:<26} event {event_id}  -> recorded, no fulfilment")
    print()

    # the ledger produced by the replay
    print("Fulfilment ledger")
    for row in ledger:
        print(f"    {row['ts']}  {row['order_id']}  {row['action']}  "
              f"txid={fmt(row['txid'])}  merchant_amount={fmt(row['merchant_amount'])} "
              f"{row['currency']}")
    print()

    # per-order count of final paid deliveries
    print("Final paid deliveries per order")
    for order_id, count in sorted(paid_deliveries_per_order.items()):
        print(f"    final '{FINAL_PAID_STATUS}' deliveries for {order_id}: {count} "
              f"(event-id-only dedupe would fulfil {count}x, order-level dedupe: 1x)")
    print()

    # reconcile against the exported invoice list and ledger.csv
    print("Reconciliation")
    by_order = {inv["order_id"]: inv for inv in invoices}
    mismatch = []

    paid_orders = {o for o, inv in by_order.items()
                   if inv["payment_status"] == FINAL_PAID_STATUS and inv["is_final"]}
    failed_orders = {o for o, inv in by_order.items()
                     if inv["payment_status"] == "fail"}
    open_orders = set(by_order) - paid_orders - failed_orders

    print(f"    invoices total:                {len(invoices)}")
    print(f"    paid and fulfilled:            {len(paid_orders)}  "
          f"({', '.join(sorted(paid_orders))})")
    print(f"    failed, no fulfilment:         {len(failed_orders)}  "
          f"({', '.join(sorted(failed_orders))}, txid absent)")
    print(f"    never finalised:               {len(open_orders)}  "
          f"({', '.join(sorted(open_orders))}, status=wait, is_final=false)")

    if set(fulfilled_orders) != paid_orders:
        mismatch.append(f"fulfilled orders {sorted(fulfilled_orders)} != paid invoices {sorted(paid_orders)}")
    for order_id in paid_orders:
        inv = by_order[order_id]
        row = next((r for r in ledger if r["order_id"] == order_id), None)
        if row is None:
            mismatch.append(f"{order_id}: no ledger row produced for a paid invoice")
        elif row["txid"] != inv["txid"] or row["merchant_amount"] != inv["merchant_amount"]:
            mismatch.append(f"{order_id}: ledger row does not match invoice record")

    expected_rows = []
    with (FIXTURES / "ledger.csv").open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            expected_rows.append(row)

    if not expected_rows:
        ledger_match = False
        mismatch.append("reference ledger fixtures/ledger.csv is empty")
    else:
        columns = list(expected_rows[0].keys())
        computed_rows = [
            {k: (row[k] if row[k] is not None else "") for k in columns}
            for row in ledger
        ]
        # row order inside the export is not part of the contract: compare sorted
        key = lambda r: tuple(str(r.get(c, "")) for c in columns)  # noqa: E731
        ledger_match = sorted(map(key, computed_rows)) == sorted(map(key, expected_rows))
    print(f"    expected ledger (fixtures/ledger.csv): {len(expected_rows)} rows, "
          f"matches replay output: {'PASS' if ledger_match else 'FAIL'}")
    if not ledger_match and expected_rows:
        mismatch.append("computed ledger differs from fixtures/ledger.csv")

    if bad_signs:
        mismatch.append(f"{bad_signs} deliveries with invalid signature")

    print()
    if mismatch:
        for item in mismatch:
            print(f"    MISMATCH: {item}")
        print("Result: FAIL")
        return 1
    print("Result: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
