"""The normalized promotion record every promotion source yields.

Sources (bank sites, wallet APIs, aggregators, the offline sample) differ; they all map
their data to `PromotionRecord` and load it through `promotions_resource`, so dbt and
the API only ever see one shape: `raw.promotions`.

History: the resource uses dlt's `scd2` merge strategy with `merge_key="provider"`.
Each run is a full snapshot of one provider. A promotion whose terms change gets a new
row version; one that disappears is retired (`_dlt_valid_to` is set), never deleted.
Other providers' rows are untouched, so many pipelines can load the same table.
"""

from collections.abc import Iterable, Iterator
from datetime import date
from enum import StrEnum
from typing import Any

import dlt
from pydantic import BaseModel, Field, model_validator


class Category(StrEnum):
    supermarket = "supermarket"
    food = "food"
    gym = "gym"
    events = "events"
    transport = "transport"
    travel = "travel"
    fuel = "fuel"
    shopping = "shopping"
    other = "other"


class BenefitType(StrEnum):
    percent_off = "percent_off"  # discount at checkout
    cashback = "cashback"  # refunded later (reintegro), usually capped
    fixed_amount = "fixed_amount"  # flat amount off
    installments = "installments"  # interest-free installments


class PaymentKind(StrEnum):
    credit = "credit"
    debit = "debit"
    prepaid = "prepaid"
    wallet = "wallet"


class PaymentMethod(BaseModel):
    """A payment method a promotion requires. `None` means "any" for that field."""

    issuer: str | None = None  # bank or wallet, e.g. "Banco Norte"
    network: str | None = None  # visa, mastercard, amex, ...
    kind: PaymentKind | None = None


class PromotionRecord(BaseModel):
    provider: str = Field(description="Source that published it; the scd2 partition")
    external_id: str = Field(description="Stable id within the provider")
    title: str
    description: str | None = None
    merchant: str
    category: Category
    benefit_type: BenefitType
    discount_pct: float | None = Field(default=None, ge=0, le=100)
    discount_amount: float | None = Field(default=None, ge=0)
    cap_amount: float | None = Field(default=None, ge=0, description="Max savings per purchase")
    min_purchase: float | None = Field(default=None, ge=0)
    installments: int | None = Field(default=None, ge=1)
    currency: str = "ARS"
    payment_methods: list[PaymentMethod] = Field(
        default_factory=list, description="Any of these qualifies; empty means any method"
    )
    days_of_week: list[int] = Field(
        default_factory=list, description="0=Monday..6=Sunday; empty means every day"
    )
    valid_from: date
    valid_to: date
    channel: str | None = None  # in_store, online, both
    url: str | None = None

    @model_validator(mode="after")
    def _check(self) -> "PromotionRecord":
        if self.valid_to < self.valid_from:
            raise ValueError(f"{self.external_id}: valid_to is before valid_from")
        if any(d < 0 or d > 6 for d in self.days_of_week):
            raise ValueError(f"{self.external_id}: days_of_week must be 0..6")
        percent = self.benefit_type in (BenefitType.percent_off, BenefitType.cashback)
        if percent and self.discount_pct is None:
            raise ValueError(f"{self.external_id}: {self.benefit_type} needs discount_pct")
        if self.benefit_type == BenefitType.fixed_amount and self.discount_amount is None:
            raise ValueError(f"{self.external_id}: fixed_amount needs discount_amount")
        return self


def promotions_resource(records: Iterable[PromotionRecord | dict[str, Any]]) -> Any:
    """The `promotions` table, loaded as SCD2 history partitioned by provider."""

    @dlt.resource(
        name="promotions",
        columns=PromotionRecord,
        write_disposition={"disposition": "merge", "strategy": "scd2"},
        merge_key="provider",
    )
    def promotions() -> Iterator[dict[str, Any]]:
        for record in records:
            yield PromotionRecord.model_validate(record).model_dump(mode="json")

    return promotions
