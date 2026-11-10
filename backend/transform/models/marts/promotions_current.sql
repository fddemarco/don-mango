-- Promotions providers list right now that haven't ended: what the app searches.
select *
from {{ ref('stg_promotions') }}
where listed_to is null
  and valid_to >= current_date
