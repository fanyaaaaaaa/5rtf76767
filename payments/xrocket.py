from __future__ import annotations

import logging
from dataclasses import dataclass

import aiohttp

from config import (
    INVOICE_TTL_SEC,
    PAY_CURRENCY,
    USDT_RUB,
    XROCKET_API_MODE,
    XROCKET_API_TOKEN,
)

log = logging.getLogger(__name__)

PAY_BASE = "https://pay.api.xrocket.exchange"
LEGACY_BASE = "https://pay.xrocket.tg"


@dataclass
class Invoice:
    id: str
    pay_link: str
    status: str
    amount: str
    currency: str


def configured() -> bool:
    return bool(XROCKET_API_TOKEN)


def _unwrap(payload: dict) -> dict:
    data = payload.get("data")
    if isinstance(data, dict) and ("id" in data or "links" in data):
        return data
    return payload


def _link_from(data: dict) -> str:
    links = data.get("links") or {}
    return (
        links.get("telegramBotLink")
        or links.get("telegram_bot_link")
        or data.get("link")
        or data.get("url")
        or ""
    )


async def get_usdt_rub_rate() -> float:
    timeout = aiohttp.ClientTimeout(total=15)
    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(
                "https://api.coingecko.com/api/v3/simple/price",
                params={"ids": "tether", "vs_currencies": "rub"},
            ) as resp:
                if resp.status < 300:
                    payload = await resp.json(content_type=None)
                    rate = float((payload.get("tether") or {}).get("rub") or 0) if isinstance(payload, dict) else 0
                    if rate > 1:
                        return rate
            async with session.get("https://www.cbr-xml-daily.ru/daily_json.js") as resp:
                if resp.status < 300:
                    payload = await resp.json(content_type=None)
                    usd = ((payload.get("Valute") or {}).get("USD") or {}) if isinstance(payload, dict) else {}
                    nominal = float(usd.get("Nominal") or 1)
                    value = float(usd.get("Value") or 0)
                    if value > 0 and nominal > 0:
                        return value / nominal
    except Exception:
        log.warning("Курс USDT/RUB недоступен, берём USDT_RUB=%s из .env", USDT_RUB)
    return USDT_RUB


def rub_to_crypto(amount_rub: int, rate: float) -> str:
    if rate <= 0:
        rate = USDT_RUB
    value = amount_rub / rate
    return f"{value:.2f}"


async def create_invoice(
    *,
    amount: str,
    description: str,
    client_invoice_id: str,
    telegram_id: int,
    username: str | None,
) -> Invoice:
    if not configured():
        raise RuntimeError("Не задан XROCKET_API_TOKEN")
    timeout = aiohttp.ClientTimeout(total=30)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        if XROCKET_API_MODE == "legacy":
            headers = {"Rocket-Pay-Key": XROCKET_API_TOKEN, "Content-Type": "application/json"}
            body = {
                "amount": float(amount),
                "numPayments": 1,
                "currency": PAY_CURRENCY,
                "description": description[:1000],
                "expiredIn": INVOICE_TTL_SEC,
                "payload": client_invoice_id,
            }
            async with session.post(f"{LEGACY_BASE}/tg-invoices", headers=headers, json=body) as resp:
                payload = await resp.json(content_type=None)
                if resp.status >= 300 or payload.get("success") is False:
                    raise RuntimeError(f"xRocket error: {payload}")
                data = _unwrap(payload)
                return Invoice(
                    id=str(data.get("id")),
                    pay_link=_link_from(data),
                    status=str(data.get("status") or "active"),
                    amount=str(data.get("amount") or amount),
                    currency=str(data.get("currency") or PAY_CURRENCY),
                )

        headers = {"Authorization": f"Bearer {XROCKET_API_TOKEN}", "Content-Type": "application/json"}
        body = {
            "priceAmount": amount,
            "priceCurrency": PAY_CURRENCY,
            "description": description[:1000],
            "expiresIn": INVOICE_TTL_SEC * 1000,
            "clientInvoiceId": client_invoice_id,
            "customer": {
                "telegramId": str(telegram_id),
                "telegramUsername": username or "",
            },
        }
        async with session.post(f"{PAY_BASE}/api/v1/invoices", headers=headers, json=body) as resp:
            payload = await resp.json(content_type=None)
            if resp.status >= 300:
                raise RuntimeError(f"xRocket error {resp.status}: {payload}")
            data = _unwrap(payload)
            return Invoice(
                id=str(data.get("id")),
                pay_link=_link_from(data),
                status=str(data.get("status") or "active"),
                amount=str(data.get("priceAmount") or amount),
                currency=str(data.get("priceCurrency") or PAY_CURRENCY),
            )


async def get_invoice(invoice_id: str | None = None, client_invoice_id: str | None = None) -> Invoice | None:
    if not configured() or (not invoice_id and not client_invoice_id):
        return None
    timeout = aiohttp.ClientTimeout(total=20)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        if XROCKET_API_MODE == "legacy":
            if not invoice_id:
                return None
            headers = {"Rocket-Pay-Key": XROCKET_API_TOKEN}
            async with session.get(f"{LEGACY_BASE}/tg-invoices/{invoice_id}", headers=headers) as resp:
                if resp.status >= 300:
                    return None
                payload = await resp.json(content_type=None)
                data = _unwrap(payload)
                return Invoice(
                    id=str(data.get("id") or invoice_id),
                    pay_link=_link_from(data),
                    status=str(data.get("status") or "").lower(),
                    amount=str(data.get("amount") or ""),
                    currency=str(data.get("currency") or PAY_CURRENCY),
                )

        headers = {"Authorization": f"Bearer {XROCKET_API_TOKEN}"}
        params = {}
        if invoice_id:
            params["invoiceId"] = invoice_id
        else:
            params["clientInvoiceId"] = client_invoice_id
        async with session.get(f"{PAY_BASE}/api/v1/invoice", headers=headers, params=params) as resp:
            if resp.status >= 300:
                return None
            payload = await resp.json(content_type=None)
            data = _unwrap(payload)
            return Invoice(
                id=str(data.get("id") or invoice_id or ""),
                pay_link=_link_from(data),
                status=str(data.get("status") or "").lower(),
                amount=str(data.get("priceAmount") or ""),
                currency=str(data.get("priceCurrency") or PAY_CURRENCY),
            )


def is_paid(status: str) -> bool:
    return status.lower() in {"paid", "success", "completed"}
