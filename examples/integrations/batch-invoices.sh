#!/usr/bin/env bash
# Mint a batch of invoice links from a CSV and write an order log - no API
# calls, no key: the token is base64url("<amount>|<expiresAt>") minted
# locally; the format and its rules are in docs/link-format.md.
#
# Input CSV, no header: order_id,amount - amounts follow the page's rules
# (two decimals, minimum 1, maximum 50000).
#
# Usage: ./batch-invoices.sh orders.csv
set -euo pipefail

in="${1:?usage: batch-invoices.sh <orders.csv>}"
log="invoice-log-$(date +%Y%m%d-%H%M%S).csv"
printf 'order_id,amount,expires_at,link\n' > "$log"

while IFS=, read -r order amount; do
  [ -z "${order:-}" ] && continue                                 # skip blank lines
  if ! awk -v a="$amount" 'BEGIN{exit !(a+0>=1 && a+0<=50000)}'; then
    echo "skip $order: amount $amount outside 1..50000" >&2
    continue
  fi
  exp=$(( $(date +%s) + 14400 ))                                  # the card's four-hour window
  token=$(printf '%s|%s' "$amount" "$exp" | base64 | tr '+/' '-_' | tr -d '=')
  link="https://heleket-invoice-archive.net/?$token"
  printf '%s,%s,%s,%s\n' "$order" "$amount" "$exp" "$link" >> "$log"
  echo "$order -> $link"
done < "$in"
echo "log written: $log"
