# Promotion sources: findings and plan

Reference: [cuidaelmango.com/fuentes](https://www.cuidaelmango.com/fuentes) (checked 2026-11-10). That site lists
35,011 current promos from 39 official sources, read once a day before dawn. Its
[methodology](https://www.cuidaelmango.com/metodologia) is a good spec for us:

- Only official sources (the bank, wallet or merchant page or public API). No copying from aggregators, no manual entry.
- Daily refresh. **If a source stops answering or changes format, the run fails visibly instead of silently serving a stale catalog.**
- Most promos have no published end date. A promo counts as current while the source keeps publishing it, and is retired after it is missing for **several consecutive days**.
- Nothing is made up. A missing cap means "not published", not "no cap".

We should not use Cuida el Mango's own JSON API (`/api/promotions`) as a source: it would be copying an aggregator, which goes against the same rule. It is still useful as a **coverage benchmark** (counts per bank, merchant and category) to check our pipelines against.

## Priority sources

| Source | What it serves | How to ingest | Difficulty | Their count |
| --- | --- | --- | --- | --- |
| **MODO** | Next.js app with a backend-for-frontend (BFF) at `https://www.modo.com.ar/promos/api/rewards`. `GET /v2/banks` returns JSON with **no auth** (bank id, name, BCRA code, `hub_bank_id`, the bank's own promo URL). Promo listing: `GET /v2/filter?limit&page&banks&category_ids&payment_method&fdoweeks&source&origin` (paginated `cards` + `pagination.total_pages`), plus `/v2/search?query=…` and detail `GET /v2/benefit/{id}` (header, body, terms sections). | dlt `rest_api` source over `/v2/filter` paging, then `/v2/benefit/{id}` for cap, minimum purchase, days and terms. | **Low–medium.** It's JSON, but the API isn't public. `/v2/filter` returned `400 Validation failed` without the right `source`/`origin` values, which still need confirming (see open questions). | 2,724 (around 20 banks: Macro, BBVA, ICBC, Nación, Galicia, Santander, …) |
| **Ualá** | Next.js page rendered from Contentful. `__NEXT_DATA__` holds clean structured `promotion` entries: `brand`, `PromotionCategory`, `PromotionSpecs[]` with `titularDescuento`, `promotionPayment` (credit/prepaid), `PromotionDays`, `PromotionPlace` (Físico/Online), `PromotionDate` (end date as Spanish text), `PromotionCashback` (cap such as "$6.000 semanal"), `PromotionDisponibilidad`. | Fetch one page, parse `__NEXT_DATA__`. No API key needed. | **Low** for what the web page shows. | Web page shows only **9** featured promos, while Cuida el Mango lists **1,503**. The rest is probably the merchant-level catalog from the app, which still needs finding. |
| **BBVA** | `www.bbva.com.ar/beneficios` returns **403 from Akamai Bot Manager** to a plain HTTP client. | Promos paid through MODO already arrive through MODO, so do that first. For BBVA's own catalog (964): find the JSON the page loads in a real browser. If Akamai also blocks that, we need a real browser (Playwright) or a contact at the bank. We should **not** work around bot protection. | **High.** | 964 (own catalog, excluding MODO) |
| **Mercado Pago** | `mercadopago.com.ar/promociones` redirects to `promociones.mercadopago.com.ar`, which **no longer resolves** (NXDOMAIN on public DNS). Cuida el Mango also shows no count for it today. | No public catalog right now. Cover Mercado Pago **indirectly** through merchant sources that list it as a payment method (supermarkets, Cencosud, Farmacity, …). Re-check every few weeks. | **Blocked / no source.** | none listed |

## Other sources (one plain GET each from this machine)

Status meanings: rendered HTML or embedded JSON is easiest. A small HTML shell means the data comes from an XHR/JSON API we'd have to find. A 403 or no response means bot protection or geo-blocking.

| Tier | Sources | Signal | Expected work |
| --- | --- | --- | --- |
| **Easy**: data in the page | Personal Pay, Prex, Banco de La Pampa, Semana Nación (Banco Nación) | Next.js `__NEXT_DATA__` embedded | Parse the embedded JSON, like Ualá |
| | Clarín 365 | Nuxt payload | Parse `__NUXT__` or its API |
| | Credicoop (4,707, biggest), Banco Patagonia, La Anónima | Large server-rendered HTML | HTML parsing (selectolax), paginate |
| | Banco Hipotecario, Makro | WordPress | Try the WP REST API (`/wp-json/wp/v2/...`), else HTML |
| | Bancor, Supervielle | Next.js app router | RSC payload or the JSON API behind it |
| **Medium**: SPA shell, find the API | Galicia (1,798), Banco Macro (1,575), Banco Ciudad (1,102), Cuenta DNI, ACA (1,431), Club La Nación (852), Coto, American Express, Brubank | Small HTML shell (7–75 KB) or client-rendered | Find the XHR JSON in browser devtools, then a `rest_api` source |
| | Naranja X (5,919, the largest wallet) | Cloudflare, HTTP 500 to curl | Same as above, may need browser-like requests |
| | Supermarkets on VTEX: Jumbo/Disco/Vea, Carrefour, ChangoMás/MásOnline, Día, Farmacity | VTEX CMS pages | Low volume (10–140 each), but terms live in images and legal text: parsing is fiddly and each one breaks on its own. Valuable because they cover **every** bank and wallet at that merchant, Mercado Pago included. |
| **Hard**: blocked from here | BBVA (Akamai 403), Comafi (Cloudflare 403), Santander, ICBC, AXION (no response / timeout) | Bot protection, or geo-blocking of non-Argentine IPs | Re-test from the deployment region first. Vercel functions run in `iad1` by default; `gru1` (São Paulo) is the closest. Then decide whether a real browser is acceptable. |

## Gaps in our model and ingestion

To be fixed **before** adding real sources, because real data doesn't fit today's `PromotionRecord`:

1. **`valid_to` is required, but most real promos have no end date.** Make it optional and treat "still published" as current, like Cuida el Mango.
2. **Cap period and scope.** Real caps are "$6.000 semanal", "$30.000 por mes", "por compra", "por cuenta". `cap_amount` assumes per purchase. Add `cap_period` (purchase / day / week / month / promo) and keep the savings estimate honest (a monthly cap shared across purchases).
3. **Payment flow.** "Pagando con MODO desde la app de Comafi", "con QR", "a través de la app de YPF". Add a `flow` field (card / qr / modo / app / online) next to `{issuer, network, kind}`, so the wallet can say "I have Comafi **and** use MODO".
4. **Segments and card products.** Éminent, Platinum, Patagonia Clásica/Plus/Singular, retirees. Add an optional `segment` to `PaymentMethod`, matched like the other fields (`null` = any).
5. **Region.** Macro, Naranja X and the provincial banks are regional. Add `provinces: list[str]` (empty = whole country) and a province filter.
6. **Categories.** Ours (supermarket, food, gym, events, transport, travel, fuel, shopping) is too coarse. Cuida el Mango uses: Moda, Gastronomía, Hogar, Salud y Bienestar, Supermercados, Farmacias, Viajes, Automóvil, Entretenimiento, Educación, Servicios, Combustible. Each source maps its own taxonomy onto ours in its adapter.
7. **The same promo from two sources.** BBVA promos reach us through MODO and through BBVA. Each provider stays its own scd2 partition. Deduplicate in dbt (`marts.promotions_current`) on merchant + issuer + benefit + days, preferring the more detailed source.
8. **Keep the raw payload.** Store the source's original JSON or HTML fragment per record (a `raw` column or a sibling table), so parser fixes can be replayed without refetching.

Ingestion reliability:

- **Snapshot guard.** scd2 retires every promo missing from a run. One broken or partial fetch would retire a provider's whole catalog. Fail the run if it yields 0 records, or far fewer than the provider's last good run (for example under 50%), and never load it. This is the "fail visibly" rule.
- **Grace window.** Optionally keep a retired promo listed for N days (`_dlt_valid_to > now() - N days` in `promotions_current`) to absorb a source that flickers.
- **Fan-out.** One cron request running 39 sources in sequence won't fit in 300s (MODO alone is about 2,700 cards plus detail calls). Change the cron so it **enqueues one run per pipeline** (Vercel Queues, or one HTTP call per pipeline), and let each run finish within its own `maxDuration`. Split MODO by bank if needed.
- **Polite fetching.** Rate-limit per host, honor robots.txt, fetch once a day, use a stable User-Agent, use conditional requests where supported. No bot-protection evasion.
- **Offline tests.** Record one real response per source as a fixture (trimmed to a few promos) and test the parser as plain data in, plain data out (`PromotionRecord` out). One end-to-end test per source through `/api/pipelines/{id}/run` with the HTTP call monkeypatched. Never hit the network in tests.
- **Parsers for Spanish text.** Shared, pure helpers for "30% de reintegro", "Tope $30.000 por mes", "Lunes y Miércoles", "30 de noviembre de 2026", "6 cuotas sin interés". All sources need them, and they test cheaply.

## Features inspired by Cuida el Mango

In rough order of value for effort:

1. **Sources page** (`/sources`): per provider, the last successful run, the current promo count, the official URL, and a failure badge. We already have `pipeline` and `run`; this is mostly a page. It builds trust and doubles as our monitoring.
2. **"Spend up to $X"**: `cap / pct`, the purchase amount that uses up the cap. Pure arithmetic on existing fields, a strong hint.
3. **"Best today" per category**: the top saving per category for today's weekday across all issuers (or only the user's wallet).
4. **Day selector**: Today / Tomorrow / a specific weekday / the whole week (we already filter by day).
5. **Landing pages** per bank, merchant and category (`/promociones/{bank}`, …). Good for SEO, and the API already filters by these.
6. **Report a wrong promo**: a feedback button that stores a row (promo version id plus a note). It needs a table, not accounts.
7. **Monthly plan**: for the user's wallet and typical spend per category, which card to use on which day this month, respecting monthly caps. It needs `cap_period` (gap 2) and is the main differentiator. Their version sits behind sign-up.
8. **Store locations / map**: some sources publish addresses or coordinates (Cuida el Mango has 52,549 stores). Later; it needs a `locations` child table.
9. **Accounts** (to sync the wallet across devices): only after the above. The browser-stored wallet is enough for now.

## Next steps

1. **Model and reliability first** (gaps 1–5, 8, snapshot guard, cron fan-out) with tests. A real source is not worth adding before this.
2. **MODO** source: confirm the `/v2/filter` parameters, then build `modo_promotions`. That brings about 20 banks, BBVA's MODO promos included, in one source.
3. **Ualá** source from `__NEXT_DATA__` (small, clean). In parallel, find where the 1,500 merchant promos come from.
4. **Easy tier**: Personal Pay, Prex, Semana Nación, Credicoop (the largest catalog), Clarín 365.
5. **Sources page** and **"spend up to"** (features 1–2) once 2–3 real sources run daily.
6. **Medium tier** by catalog size: Naranja X, Galicia, Macro, ACA, Ciudad.
7. **Hard tier** (BBVA's own catalog, Santander, ICBC, Comafi, AXION): re-test from `gru1`, then decide on a headless browser per source.
8. **Mercado Pago**: through merchant sources; re-check whether an official catalog comes back.

## Open questions

- **MODO parameters.** Finding the right `source`/`origin` values for `/v2/filter` takes a few test requests against MODO's internal (non-public) API. Is that acceptable to you? The alternative is reading them from the browser's network tab once.
- **Terms of use.** Reading banks' public promo pages and the JSON behind them is what Cuida el Mango does, but each site's terms differ. Decide whether to review them per source before going to production.
- **Headless browser.** Is a Playwright-based fetch acceptable for the hard tier (heavier Vercel function, more fragile), or do we skip sources that require one?
- **Deployment region.** Move the `api` function to `gru1` if Argentine sites geo-block US IPs. That also lowers latency for Argentine users.
