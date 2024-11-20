#!/usr/bin/env python3
"""Offline processing of recorded Heleket invoice webhook fixtures.

Reads the dataset in ``fixtures/`` and re-processes the flow that the old
staging environment produced between 2024 and 2025:

    invoice -> webhook events (with duplicates) -> fulfilment ledger

The script uses only the standard library and touches nothing outside the
repository: it does not call the Heleket API and does not write any file.
A run is deterministic on this dataset.

Usage:
    python examples/replay-events.py
"""

from __future__ import annotations

import base64
import hashlib
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = REPO_ROOT / "fixtures"

# Signing key for the fixtures only. It is published together
# with the dataset on purpose and is not a production secret.
DEMO_API_KEY = "b41d8f6c2a97e3501d4f8c6b3e09a752"

FINAL_PAID_STATUS = "paid"


def canonical_json(payload: dict) -> str:
    """Serialize a webhook payload the way the signing scheme expects."""
    return json.dumps(payload, separators=(",", ":"), ensure_ascii=False)


def expected_sign(payload: dict) -> str:
    """Heleket-style webhook signature: md5(base64(json) + api_key)."""
    encoded = base64.b64encode(canonical_json(payload).encode("utf-8")).decode("ascii")
    return hashlib.md5((encoded + DEMO_API_KEY).encode("utf-8")).hexdigest()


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

    # ------------------------------------------------------------------
    # 1. Signature verification
    # ------------------------------------------------------------------
    print("[1] Webhook signature verification")
    bad_signs = 0
    for delivery in deliveries:
        ok = delivery.get("sign") == expected_sign(delivery["payload"])
        if not ok:
            bad_signs += 1
            print(f"    FAIL {delivery['event_id']} signature mismatch")
    print(f"    ok {len(deliveries) - bad_signs}/{len(deliveries)} deliveries carry "
          f"md5(base64(json) + demo key) signatures")
    print()

    # ------------------------------------------------------------------
    # 2. Replay: dedupe deliveries, fulfil exactly once per order
    # ------------------------------------------------------------------
    print("[2] Replay of webhook deliveries")
    seen_event_ids: set[str] = set()
    fulfilled_orders: dict[str, dict] = {}
    ledger: list[dict] = []

    for delivery in deliveries:
        payload = delivery["payload"]
        order_id = payload["order_id"]
        status = payload["payment_status"]
        is_final = bool(payload["is_final"])
        event_id = delivery["event_id"]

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
                "note": "webhook replay",
            })
            print(f"    {order_id}  {state:<26} event {event_id}  -> fulfilled")
        else:
            print(f"    {order_id}  {state:<26} event {event_id}  -> recorded, no fulfilment")
    print()

    # ------------------------------------------------------------------
    # 3. The ledger that the replay produced
    # ------------------------------------------------------------------
    print("[3] Fulfilment ledger produced by the replay")
    for row in ledger:
        print(f"    {row['ts']}  {row['order_id']}  {row['action']}  "
              f"txid={fmt(row['txid'])}  merchant_amount={fmt(row['merchant_amount'])} "
              f"{row['currency']}")
    print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
