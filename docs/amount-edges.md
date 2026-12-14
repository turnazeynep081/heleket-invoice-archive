# Amount edges, late transfers, and a dead site

The card is a view. The invoice is a record. Every case below is about the record, and every one of them is resolved from the chain plus the order reference — never from the card's state.

## Underpayment

The tolerance is 2 % of the invoice amount and it runs one way. Inside the band the invoice settles at the amount received; below it the invoice stays open as `wrong_amount_waiting` and the same address keeps accepting the remainder.

So: read the hash, count what arrived, and decide.

- inside the band — settle, note the difference, do not ask for it;
- below the band — the remainder goes to the **same** address with the same order reference, and the two transfers are summed by the invoice;
- never open a second invoice for the difference: that produces a second record for one order.

## Overpayment

Credited in full, and the build does not send anything back by itself — there is no refund path in an invoice. The excess sits on the settlement address and needs a manual transfer from whoever controls it.

So: settle the order, then agree the excess with the payer in writing before it is returned. Do not return it out of your own pocket before the incoming transfer is confirmed.

## A transfer after the four-hour mark

The countdown closes the card, not the address. A TRC-20 address has no notion of an invoice and keeps receiving.

Late money is not lost, but it is also not credited automatically: the match against the invoice record is manual. So: keep the hash, compare the sending address with the payer's address from the earlier part of the conversation, and settle once the transfer is identified. Do not ask for a second payment before the first is traced.

## The site is down at 03:00 and the payer already sent

The chain is unaffected; only the view is gone.

| What still works | What is gone |
| --- | --- |
| The address the payer used | The card, the countdown, the status |
| The transfer, fully confirmed | Any auto-match to the invoice |
| The order reference in your own records | — |

To close such a case: find the transfer by the settlement address on a block explorer, match the payer's address and amount against the order, keep both hashes. Nothing about the invoice needs to work for that.

## What the payout step means

Tokens arrive on the settlement address, not on the merchant's wallet, because the gateway holds the settlement side. The release to the merchant's own address is a separate transfer with its own hash. A finished order has two hashes — the payer's and the payout's — and the second is the one that proves the merchant was paid.

That is the single largest structural difference from a plain transfer to your own wallet, and it is worth saying out loud: **the payer's hash proves the client paid, only the payout hash proves you were paid.**
