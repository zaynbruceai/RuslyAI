"""Premium plan catalog — payment-provider agnostic.

A plan is just "N days of premium for a price". Telegram Stars is the first
provider; local card providers (Payme, Click, Uzcard, Humo) can be added later
by creating their own invoices for the same plan ids and crediting `plan.days`
on success via `db.credit_plan`. The `payload` doubles as the invoice payload
and the key used to look a plan back up when a payment succeeds.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.config import settings


@dataclass(frozen=True)
class Plan:
    id: str
    days: int
    stars: int  # Telegram Stars price (other providers add their own amount later)

    @property
    def payload(self) -> str:
        return f"plan_{self.id}"


def _build() -> dict[str, Plan]:
    plans = [
        Plan("weekly", settings.plan_weekly_days, settings.plan_weekly_stars),
        Plan("monthly", settings.plan_monthly_days, settings.plan_monthly_stars),
        Plan("quarterly", settings.plan_quarterly_days, settings.plan_quarterly_stars),
    ]
    return {p.id: p for p in plans}


PLANS: dict[str, Plan] = _build()
# Order shown to users; "monthly" is the anchor / most-popular plan.
PLAN_ORDER = ["weekly", "monthly", "quarterly"]
DEFAULT_PLAN = "monthly"

_BY_PAYLOAD = {p.payload: p for p in PLANS.values()}


def plan_by_payload(payload: str) -> Plan | None:
    return _BY_PAYLOAD.get(payload)
