# Integrations - tiny starting points

Three stubs that mint a payment link without a browser, an account or a
merchant key. The token is `base64url("<amount>|<expiresAt>")` minted
locally; the format, its rules (at most two decimals, minimum 1, maximum
50000) and what the token is not are written up in
[docs/link-format.md](../../docs/link-format.md).

- `telegram-bot.py` - an aiogram stub: `/invoice 500` replies with a ready
  link, validated against the same bounds.
- `nextjs-route.ts` - a Next.js route handler: `POST /api/invoice`
  `{"amount": 500}` returns the URL, `400` on an out-of-bounds amount.
- `batch-invoices.sh` - mints one link per CSV row and writes a log with
  the expiry and the link per order.

The same mint is exposed as an MCP server, `create_invoice(amount, network)`,
in [heleket-invoice-mcp](https://github.com/turnazeynep081/heleket-invoice-mcp)
and described on the
[MCP page](https://turnazeynep081.github.io/heleket-invoice-archive-docs/mcp.html)
of the docs mirror - so an agent can call it as a tool instead of copying
the code above.

Payment links are best opened on the phone that will pay - the wallet
hand-off works there on every supported network; a desktop browser needs an
extension and adds friction.
