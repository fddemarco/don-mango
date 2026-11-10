"""Search current promotions, filtered by the user's payment methods."""

from datetime import date
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field, TypeAdapter
from sqlalchemy import text

from app.db import get_engine
from app.etl.promotions import BenefitType, Category, PaymentKind, PaymentMethod
from app.marts import SAVINGS_SQL, marts_ready

router = APIRouter(prefix="/promotions", tags=["promotions"])

PaymentMethodList = TypeAdapter(list[PaymentMethod])


class PromotionSearch(BaseModel):
    wallet: list[PaymentMethod] | None = Field(
        default=None,
        description="Only promotions payable with one of these methods (None: no filter)",
    )
    category: Category | None = None
    q: str | None = Field(default=None, description="Matches title, merchant or description")
    day: date | None = Field(default=None, description="Promotions valid that day (default today)")
    amount: float | None = Field(default=None, gt=0, description="Purchase amount to estimate")
    limit: int = Field(default=100, ge=1, le=500)


class Promotion(BaseModel):
    promotion_key: str
    provider: str
    title: str
    description: str | None
    merchant: str
    category: Category
    benefit_type: BenefitType
    discount_pct: float | None
    discount_amount: float | None
    cap_amount: float | None
    min_purchase: float | None
    installments: int | None
    currency: str
    payment_methods: list[PaymentMethod]
    days_of_week: list[int]
    valid_from: date
    valid_to: date
    channel: str | None
    url: str | None
    estimated_savings: float | None = Field(description="For `amount`, when given")


class Catalog(BaseModel):
    categories: list[Category]
    kinds: list[PaymentKind]
    issuers: list[str]
    networks: list[str]


# A promotion matches a wallet entry when each of its issuer/network/kind is unset (any)
# or equal to the entry's. Promotions without payment methods match every wallet.
WALLET_MATCH_SQL = """
(
    cast(:wallet as jsonb) is null
    or jsonb_array_length(payment_methods) = 0
    or exists (
        select 1
        from jsonb_array_elements(payment_methods) as pm
        cross join jsonb_to_recordset(cast(:wallet as jsonb))
            as w (issuer text, network text, kind text)
        where (pm ->> 'issuer' is null or pm ->> 'issuer' = w.issuer)
          and (pm ->> 'network' is null or pm ->> 'network' = w.network)
          and (pm ->> 'kind' is null or pm ->> 'kind' = w.kind)
    )
)
"""


@router.post("/search")
def search_promotions(body: PromotionSearch) -> list[Promotion]:
    day = body.day or date.today()
    wallet = (
        None
        if body.wallet is None
        else PaymentMethodList.dump_json(body.wallet).decode()  # serialized for jsonb
    )
    query = f"""
        select *,
            case when cast(:amount as double precision) is null then null
                 else {SAVINGS_SQL} end as estimated_savings
        from marts.promotions_current
        where valid_from <= :day and valid_to >= :day
          and (jsonb_array_length(days_of_week) = 0
               or days_of_week @> to_jsonb(extract(isodow from cast(:day as date))::int - 1))
          and (cast(:category as text) is null or category = :category)
          and (cast(:q as text) is null
               or title ilike :pattern or merchant ilike :pattern or description ilike :pattern)
          and {WALLET_MATCH_SQL}
        order by estimated_savings desc nulls last, discount_pct desc nulls last, title
        limit :limit
    """
    params: dict[str, Any] = {
        "day": day,
        "category": body.category and body.category.value,
        "q": body.q,
        "pattern": f"%{body.q}%",
        "wallet": wallet,
        "amount": body.amount,
        "limit": body.limit,
    }
    with get_engine().connect() as conn:
        if not marts_ready(conn):
            return []
        rows = conn.execute(text(query), params).mappings().all()
    return [Promotion.model_validate(dict(r)) for r in rows]


@router.get("/catalog")
def catalog() -> Catalog:
    """Values to filter by and to build a wallet from (issuers/networks seen in the data)."""
    issuers: list[str] = []
    networks: list[str] = []
    with get_engine().connect() as conn:
        if marts_ready(conn):
            rows = conn.execute(
                text(
                    """
                    select distinct pm ->> 'issuer', pm ->> 'network'
                    from marts.promotions_current,
                         jsonb_array_elements(payment_methods) as pm
                    union
                    select distinct issuer, network from marts.promotion_days
                    """
                )
            ).all()
            issuers = sorted({i for i, _ in rows if i})
            networks = sorted({n for _, n in rows if n})
    return Catalog(
        categories=list(Category), kinds=list(PaymentKind), issuers=issuers, networks=networks
    )
