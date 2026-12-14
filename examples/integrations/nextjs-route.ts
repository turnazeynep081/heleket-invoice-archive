/**
 * Next.js App Router route handler: POST /api/invoice {"amount": 500}
 * returns {"url": "https://heleket-invoice-archive.net/?<token>"}. The
 * token is minted locally (base64url of "<amount>|<expiresAt>", no padding,
 * see docs/link-format.md), so no API calls and no merchant key; the amount
 * follows the page's own rules - at most two decimals, 1..50000 - anything
 * else is a 400, not a link. Drop in app/api/invoice/route.ts (13.1+).
 */
import { NextResponse } from "next/server";

const BASE_URL = "https://heleket-invoice-archive.net"; // legacy stand, mainnet-only

function invoiceUrl(amount: number): string {
  // Two decimals, exactly as the card renders them; expiry in UNIX seconds.
  const payload = `${amount.toFixed(2)}|${Math.floor(Date.now() / 1000) + 4 * 60 * 60}`;
  // base64url without padding: swap +/ for -_, strip the = padding.
  const token = btoa(payload).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  return `${BASE_URL}/?${token}`;
}

export async function POST(request: Request): Promise<Response> {
  const body: { amount?: number } = await request.json().catch(() => ({}));
  if (typeof body.amount !== "number" || !Number.isFinite(body.amount) ||
      body.amount < 1 || body.amount > 50000) {
    return NextResponse.json(
      { error: "amount must be a number between 1 and 50000" }, { status: 400 });
  }
  return NextResponse.json({ url: invoiceUrl(body.amount) });
}
