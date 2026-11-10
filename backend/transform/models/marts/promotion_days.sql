{{ config(indexes=[{"columns": ["day", "issuer"]}]) }}

-- One row per (day, promotion version, payment method) on which the promotion applied,
-- over the last `history_days` days. The basis for "which bank pays back best".
--
-- A version applies from when it was published (the first version is trusted back to its
-- own `valid_from`) until it was replaced or withdrawn, within valid_from..valid_to, on
-- its days of the week.
with versions as (
    select
        *,
        case
            when row_number() over (partition by promotion_key order by listed_from) = 1
                then valid_from
            else greatest(valid_from, listed_from::date)
        end as applies_from,
        least(valid_to, coalesce(listed_to::date - 1, current_date), current_date) as applies_to
    from {{ ref('stg_promotions') }}
),

days as (
    select
        d::date as day,
        v.*
    from versions as v
    cross join lateral generate_series(
        greatest(v.applies_from, current_date - {{ var('history_days') }}),
        v.applies_to,
        interval '1 day'
    ) as d
    where jsonb_array_length(v.days_of_week) = 0
        or v.days_of_week @> to_jsonb(extract(isodow from d)::int - 1)
)

select
    days.day,
    days.promotion_key,
    days.version_id,
    days.provider,
    days.merchant,
    days.category,
    days.benefit_type,
    days.discount_pct,
    days.discount_amount,
    days.cap_amount,
    days.min_purchase,
    days.installments,
    pm.method ->> 'issuer' as issuer,
    pm.method ->> 'network' as network,
    pm.method ->> 'kind' as kind
from days
cross join lateral jsonb_array_elements(
    case
        when jsonb_array_length(days.payment_methods) = 0 then '[{}]'::jsonb
        else days.payment_methods
    end
) as pm (method)
