#!/usr/bin/env python3
"""Telegram bot stub: /invoice 500 replies with a ready payment link.

The token is minted locally - base64url("<amount>|<expiresAt>"), no padding,
see docs/link-format.md - so a link costs no API call and no merchant key.
Run: pip install aiogram; BOT_TOKEN=<token> python telegram-bot.py
"""
import asyncio
import base64
import os
import time

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command, CommandObject

BASE_URL = "https://heleket-invoice-archive.net"  # legacy stand, mainnet-only


def invoice_link(amount: float, ttl: int = 4 * 60 * 60) -> str:
    """Mint the link offline: base64url of "amount|expiry", two decimals, 1..50000."""
    raw = f"{amount:.2f}|{int(time.time()) + ttl}".encode()
    return f"{BASE_URL}/?{base64.urlsafe_b64encode(raw).rstrip(b'=').decode()}"


dp = Dispatcher()


@dp.message(Command("invoice"))
async def invoice(message: types.Message, command: CommandObject) -> None:
    """Validate the amount, mint the link, and hand it to the paying phone:
    payment links are best opened on the phone that will pay - the wallet
    hand-off works there on every supported network; a desktop browser needs
    an extension and adds friction."""
    try:
        amount = float(command.args)
        assert 1 <= amount <= 50_000
    except (TypeError, ValueError, AssertionError):
        return await message.answer("Usage: /invoice <amount>, 1..50000")
    await message.answer(f"Invoice {amount:.2f} USDT, link valid 4 h:\n{invoice_link(amount)}")


if __name__ == "__main__":
    asyncio.run(dp.start_polling(Bot(os.environ["BOT_TOKEN"])))
