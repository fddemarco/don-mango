"""Historical aggregates: which issuers (banks, wallets) give back the most over time."""

from datetime import date
from typing import Any

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.db import get_engine
from app.etl.promotions import Category, PaymentKind
from app.marts import SAVINGS_SQL, marts_ready

router = APIRouter(prefix="/insights", tags=["insights"])


class IssuerScore(BaseModel):
    issuer: str
    avg_daily_savings: float = Field(
        description="Best savings on `amount` the issuer offered each day, averaged over the "
        "window (days without promotions count as 0). The ranking metric."
    )
    best_savings: float
    days_with_promotions: int
    avg_active_promotions: float
    avg_discount_pct: float | None


class IssuerMonth(BaseModel):
    month: date
    issuer: str
    avg_daily_savings: float
    days_with_promotions: int


# Best savings each issuer offered per day, for the shared filters.
DAILY_SQL = f"""
select day, issuer,
    max({SAVINGS_SQL}) as best_savings,
    count(distinct promotion_key) as promotions,
    avg(discount_pct) as avg_pct
from marts.promotion_days
where day > current_date - cast(:days as int)
  and issuer is not null
  and (cast(:category as text) is null or category = :category)
  and (cast(:kind as text) is null or kind is null or kind = :kind)
group by day, issuer
"""


def _params(
    category: Category | None, kind: PaymentKind | None, days: int, amount: float
) -> dict[str, Any]:
    return {
        "category": category and category.value,
        "kind": kind and kind.value,
        "days": days,
        "amount": amount,
    }


@router.get("/issuers")
def rank_issuers(
    category: Category | None = None,
    kind: PaymentKind | None = None,
    days: int = Query(90, ge=7, le=365),
    amount: float = Query(50000, gt=0, description="Typical purchase to value promotions at"),
) -> list[IssuerScore]:
    """Issuers ranked by how much they historically saved on a typical purchase."""
    query = f"""
        with daily as ({DAILY_SQL})
        select issuer,
            sum(best_savings) / cast(:days as int) as avg_daily_savings,
            max(best_savings) as best_savings,
            count(*) as days_with_promotions,
            avg(promotions) as avg_active_promotions,
            avg(avg_pct) as avg_discount_pct
        from daily
        group by issuer
        order by avg_daily_savings desc, issuer
    """
    with get_engine().connect() as conn:
        if not marts_ready(conn):
            return []
        rows = conn.execute(text(query), _params(category, kind, days, amount)).mappings()
        return [IssuerScore.model_validate(dict(r)) for r in rows]


@router.get("/issuers/monthly")
def issuers_by_month(
    category: Category | None = None,
    kind: PaymentKind | None = None,
    days: int = Query(180, ge=28, le=365),
    amount: float = Query(50000, gt=0),
) -> list[IssuerMonth]:
    """The same metric per calendar month, to see trends."""
    query = f"""
        with daily as ({DAILY_SQL}),
        monthly as (
            select date_trunc('month', day)::date as month, issuer, best_savings from daily
        )
        select month, issuer,
            -- divide by the month's days inside the window, so partial months compare fairly
            sum(best_savings) / (
                least((month + interval '1 month')::date - 1, current_date)
                - greatest(month, current_date - cast(:days as int) + 1) + 1
            ) as avg_daily_savings,
            count(*) as days_with_promotions
        from monthly
        group by month, issuer
        order by month, issuer
    """
    with get_engine().connect() as conn:
        if not marts_ready(conn):
            return []
        rows = conn.execute(text(query), _params(category, kind, days, amount)).mappings()
        return [IssuerMonth.model_validate(dict(r)) for r in rows]
