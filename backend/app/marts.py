"""Shared SQL for reading the dbt marts (`marts.*`), which the API serves from.

Marts exist once the cron (or `make seed`) has loaded data and run `dbt build`. Until
then the read endpoints return empty results instead of failing.
"""

from sqlalchemy import Connection, text

# Estimated savings (in the promotion's currency) for a purchase of :amount, honoring the
# minimum purchase and the per-purchase cap. Installments save nothing nominal.
SAVINGS_SQL = """
case
    when cast(:amount as double precision) < coalesce(min_purchase, 0) then 0
    when benefit_type in ('percent_off', 'cashback') then
        least(discount_pct / 100 * cast(:amount as double precision),
              coalesce(cap_amount, 'Infinity'::double precision))
    when benefit_type = 'fixed_amount' then
        least(discount_amount, cast(:amount as double precision))
    else 0
end
"""


def marts_ready(conn: Connection) -> bool:
    return bool(conn.execute(text("SELECT to_regclass('marts.promotion_days')")).scalar())
