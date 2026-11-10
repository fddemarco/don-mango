"""Offline, deterministic promotions with fictional banks and merchants.

Use it to develop and demo the app without network access, and as the reference for
real sources. Every week of the calendar gets its own seeded set of promotions, so runs
are stable and new promotions appear as `as_of` advances. Real feeds only list current
offers; `history_days` also emits recently expired ones so a fresh database already has
history for the "best banks" ranking.
"""

import random
from collections.abc import Iterator
from datetime import date, timedelta
from typing import Any

import dlt

from app.etl.promotions import (
    BenefitType,
    Category,
    PaymentKind,
    PaymentMethod,
    PromotionRecord,
    promotions_resource,
)

PROVIDER = "sample"

# issuer -> (kinds it offers, networks, generosity: shifts discount size and frequency)
ISSUERS: dict[str, tuple[list[PaymentKind], list[str | None], float]] = {
    "Banco Norte": ([PaymentKind.credit, PaymentKind.debit], ["visa", "mastercard"], 1.3),
    "Banco del Plata": ([PaymentKind.credit, PaymentKind.debit], ["visa", "amex"], 1.0),
    "Banco Federal Sur": ([PaymentKind.credit], ["mastercard"], 0.8),
    "Banco Andino": ([PaymentKind.credit, PaymentKind.debit], ["visa"], 1.1),
    "Billetera Mango": ([PaymentKind.wallet], [None], 1.2),
    "PagoYa": ([PaymentKind.wallet, PaymentKind.prepaid], [None, "mastercard"], 0.9),
}

MERCHANTS: dict[Category, list[str]] = {
    Category.supermarket: ["SuperAhorro", "Mercado Central", "Hiper Familia"],
    Category.food: ["Pizzería Don Tano", "Café del Sur", "Burger Lab", "PideYa Delivery"],
    Category.gym: ["FitClub", "MegaGym"],
    Category.events: ["TicketYa", "Teatro del Puerto"],
    Category.transport: ["Tren Metropolitano", "Bus Interurbano", "Viajá Rides"],
    Category.travel: ["VuelaBarato", "Hoteles del Sur", "Pasajes Online"],
    Category.fuel: ["Estación Ruta"],
    Category.shopping: ["Tienda Moda", "ElectroHogar"],
}

DAY_NAMES = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def _week_promotions(week_start: date, seed: int) -> Iterator[PromotionRecord]:
    rng = random.Random(f"{seed}:{week_start.isoformat()}")
    for issuer, (kinds, networks, generosity) in ISSUERS.items():
        for n in range(rng.randint(1, round(3 * generosity))):
            category = rng.choice(list(MERCHANTS))
            merchant = rng.choice(MERCHANTS[category])
            kind = rng.choice(kinds)
            network = rng.choice(networks)
            start = week_start + timedelta(days=rng.randint(0, 6))
            end = start + timedelta(days=rng.choice([6, 13, 29, 59]))
            days = sorted(rng.sample(range(7), rng.choice([1, 2, 7])))
            days = [] if len(days) == 7 else days
            benefit = rng.choices(
                [BenefitType.percent_off, BenefitType.cashback, BenefitType.installments],
                weights=[5, 4, 2],
            )[0]
            pct = cap = installments = None
            if benefit == BenefitType.installments:
                installments = rng.choice([3, 6, 12])
                title = f"{installments} cuotas sin interés en {merchant}"
            else:
                pct = float(min(50, round(rng.choice([10, 15, 20, 25, 30]) * generosity / 5) * 5))
                cap = float(rng.choice([5000, 10000, 15000, 25000]) * generosity // 1000 * 1000)
                verb = "reintegro" if benefit == BenefitType.cashback else "off"
                title = f"{pct:.0f}% {verb} en {merchant}"
            if days:
                title += " (" + ", ".join(DAY_NAMES[d] for d in days) + ")"
            yield PromotionRecord(
                provider=PROVIDER,
                external_id=f"{week_start.isoformat()}-{issuer}-{n}".lower().replace(" ", "-"),
                title=title,
                description=f"Pagando con {issuer} ({kind.value}).",
                merchant=merchant,
                category=category,
                benefit_type=benefit,
                discount_pct=pct,
                cap_amount=cap,
                min_purchase=rng.choice([None, 10000.0, 20000.0]),
                installments=installments,
                payment_methods=[PaymentMethod(issuer=issuer, network=network, kind=kind)],
                days_of_week=days,
                valid_from=start,
                valid_to=end,
                channel=rng.choice(["in_store", "online", "both"]),
            )


def sample_promotions(as_of: date, history_days: int, seed: int) -> Iterator[PromotionRecord]:
    """Promotions published as of `as_of`: running, announced (next 2 weeks) or recently ended."""
    oldest = as_of - timedelta(days=history_days)
    week = oldest - timedelta(days=oldest.weekday() + 63)  # longest promo is 60 days
    while week <= as_of + timedelta(days=14):
        for promo in _week_promotions(week, seed):
            if promo.valid_to >= oldest and promo.valid_from <= as_of + timedelta(days=14):
                yield promo
        week += timedelta(weeks=1)


@dlt.source(name="sample_promotions")
def sample_promotions_source(
    as_of: str | None = None, history_days: int = 180, seed: int = 7
) -> Any:
    day = date.fromisoformat(as_of) if as_of else date.today()
    return promotions_resource(sample_promotions(day, history_days, seed))
