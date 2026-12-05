# TODO

Status as of 2026-11-10. Context and evidence: [promotion-sources-plan.md](promotion-sources-plan.md).

## Decisions needed (blocking)

- [ ] **MODO parameters.** Find the `source`/`origin` values that `GET /v2/filter` on `https://www.modo.com.ar/promos/api/rewards` needs (it currently returns `400 Validation failed`). Either allow a few test requests against MODO's non-public API (Claude's attempt was denied by the permission classifier), or copy one `/v2/filter` request from the browser's network tab on modo.com.ar/promos.
- [ ] **Terms of use.** Decide whether to review each source's terms before production.
- [ ] **Headless browser.** Decide whether Playwright is acceptable for the hard tier (BBVA, Santander, ICBC, Comafi, AXION), or whether to skip those sources.
- [ ] **Deployment region.** Decide whether to move the `api` function to `gru1` (São Paulo) in case Argentine sites geo-block US IPs.

## 1. Model and reliability (do first)

- [ ] Make `valid_to` optional: a promo is current while its source still publishes it.
- [ ] Add `cap_period` (purchase / day / week / month / promo) and update the savings estimate.
- [ ] Add payment `flow` (card / qr / modo / app / online) and update wallet matching and the wallet UI.
- [ ] Add an optional `segment` to `PaymentMethod` (Éminent, Platinum, …), matched like the other fields (`null` = any).
- [ ] Add `provinces` (empty = whole country) and a province filter.
- [ ] Expand categories: fashion, home, health, pharmacy, education, auto, services, entertainment, …
- [ ] Keep each record's raw source payload so parsers can be replayed without refetching.
- [ ] Snapshot guard: fail the run (load nothing) when a run yields 0 records or under ~50% of the provider's last good run.
- [ ] Optional grace window in `promotions_current` so one missed run doesn't retire promos.
- [ ] Cron fan-out: one run per pipeline (Vercel Queues or one HTTP call each) instead of every source in one 300s request.
- [ ] Shared pure parsers for Spanish promo text: "30% de reintegro", "Tope $30.000 por mes", "Lunes y Miércoles", "30 de noviembre de 2026", "6 cuotas sin interés".
- [ ] Polite HTTP helper: per-host rate limit, robots.txt, stable User-Agent.
- [ ] Deduplicate the same promo across providers (MODO vs the bank itself) in dbt.
- [ ] Run `make gen-api` after the model and route changes, then `make lint test`.

## 2. Priority sources

- [ ] **MODO** (`modo_promotions`): page through `/v2/filter`, read `/v2/benefit/{id}` for details, map banks via `/v2/banks`. Test against a recorded fixture. Split runs by bank if they don't fit in 300s.
- [ ] **Ualá** (`uala_promotions`): parse the Contentful `promotion` entries in `__NEXT_DATA__` on uala.com.ar/promociones (only 9 promos).
- [ ] Ualá: find where the ~1,500 merchant promos come from (Cuida el Mango has them; the web page doesn't).
- [ ] **BBVA** own catalog (964): find the JSON the page loads in a real browser. Blocked by Akamai for plain HTTP; MODO already covers BBVA's MODO promos.
- [ ] **Mercado Pago**: no public catalog (promo host gone). Cover it through merchant sources; re-check periodically.

## 3. Other sources

- [ ] Easy (data in the page): Personal Pay, Prex, Semana Nación, Banco de La Pampa, Clarín 365, Credicoop, Patagonia, La Anónima, Hipotecario, Makro, Bancor, Supervielle.
- [ ] Medium (find the API behind the page): Naranja X, Galicia, Macro, ACA, Ciudad, Cuenta DNI, Club La Nación, Coto, Amex, Brubank.
- [ ] Supermarkets on VTEX: Jumbo/Disco/Vea, Carrefour, ChangoMás/MásOnline, Día, Farmacity.
- [ ] Hard: re-test BBVA, Santander, ICBC, Comafi and AXION from `gru1`, then decide each one.

## 4. Features

- [ ] Sources page: last run, promo count, official link and a failure badge per provider.
- [ ] "Spend up to $X" (cap ÷ discount %).
- [ ] Best promo per category today.
- [ ] Day selector: today / tomorrow / a weekday / the whole week.
- [ ] Landing pages per bank, merchant and category.
- [ ] "Report a wrong promo" button (stored as a row; no accounts needed).
- [ ] Monthly plan: which card on which day, respecting monthly caps (needs `cap_period`).
- [ ] Store locations / map (later).
- [ ] Accounts to sync the wallet across devices (later).
