"""Premium plan catalog — priced in Uzbek som, charged through Telegram Payments.

A plan is just "N days of premium for a price". Checkout goes through a local
card provider (Payme / Click / Uzum) connected in @BotFather, so the student
pays with the UzCard/Humo card they already have — no Stars to buy first.

`payload` doubles as the invoice payload and the key used to look a plan back up
when `successful_payment` arrives. Adding another provider means creating its own
invoice for the same plan id and calling `db.credit_plan` on success; the
day-granting and revenue accounting are shared.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.config import settings


@dataclass(frozen=True)
class Plan:
    id: str
    days: int
    uzs: int  # price in Uzbek som (whole so'm, as the student sees it)

    @property
    def payload(self) -> str:
        return f"plan_{self.id}"

    @property
    def amount(self) -> int:
        """Invoice amount in the currency's minimal units.

        Telegram lists UZS with exp=2, so amounts are in tiyin — a 79 000 so'm
        plan is sent as 7 900 000. Getting this wrong charges 100x too little.
        """
        return self.uzs * 100

    @property
    def price_label(self) -> str:
        """`79 000` — space-grouped, the way prices are written in Uzbekistan."""
        return f"{self.uzs:,}".replace(",", " ")

    @property
    def monthly_uzs(self) -> int:
        """Price normalised to 30 days, for "only X per month" comparisons."""
        return round(self.uzs * 30 / self.days)


def _build() -> dict[str, Plan]:
    plans = [
        Plan("weekly", settings.plan_weekly_days, settings.plan_weekly_uzs),
        Plan("monthly", settings.plan_monthly_days, settings.plan_monthly_uzs),
        Plan("quarterly", settings.plan_quarterly_days, settings.plan_quarterly_uzs),
    ]
    return {p.id: p for p in plans}


# Telegram currency code for the invoice. UZS is listed with exp=2 (see
# Plan.amount), and its minimum invoice is ~12 981 so'm.
CURRENCY = "UZS"

PLANS: dict[str, Plan] = _build()
# Order shown to users; "monthly" is the anchor / most-popular plan.
PLAN_ORDER = ["weekly", "monthly", "quarterly"]
DEFAULT_PLAN = "monthly"

_BY_PAYLOAD = {p.payload: p for p in PLANS.values()}


def plan_by_payload(payload: str) -> Plan | None:
    return _BY_PAYLOAD.get(payload)
