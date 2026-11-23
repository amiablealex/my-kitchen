# 0.43.0 — Worth picking up

One additive migration (`b7e4d19c2a58`, new `stock_events` table). Built on
0.42.1. No AI, no prompt change (no eval rerun needed).

- **Stock history.** `StockEvent` (ingredient, kind, source, user, time).
  Kinds: `in` / `out` (non-staples), `used` / `cleared` (a staple's used-up
  flag), `dismissed` ("Not this time"). Sources: stock, list, receipt,
  recipe, shopping, undo. Nothing is backfilled: history starts at upgrade.
  Stock itself is still the `in_stock` boolean; the guardrail stands.
- **One writer.** `stock/history.record()` is the only way in. If the
  ingredient's newest event is the opposite kind (in/out, used/cleared) and
  under `UNDO_MINUTES` (10) old, it deletes that event instead of adding one,
  so every Undo path (stock page ×, the sheets, the suggestions page) leaves
  no trace without special-casing. Written from `stock._set_one` (add/remove),
  `service.set_stock` (bulk: sheets, receipts, pastes, Undo, Got it),
  `stock.create` (when stocked) and `history.set_staples_used`. Manage delete
  removes an ingredient's events; merge moves them to the kept ingredient.
- **The rule** (`history.suggestions()`, constants at the top of the file).
  Active, non-staple, out of stock, not covered by a kind on hand (Pasta while
  Fusilli is in), not dismissed since its last `out`, and any of:
  ran out within `RECENT_DAYS` (21, sized for a fortnightly shop that slips);
  stocked on `REGULAR_MIN_DAYS` (3) separate days in `REGULAR_DAYS` (120);
  linked in `COOKED_MIN_RECIPES` (3) chosen AI recipes, or picked as a
  must-use in `PICKED_MIN` (2) wizard briefs, in `COOKED_DAYS` (120). Staples:
  flagged when the newest `used` beats the newest `cleared`. Each item carries
  one reason line (two reasons at most).
- **"Cooked around" counts only evidence of stock.** AI recipes from plain
  generations (kind NULL / generate / regenerate), chosen, or chosen and then
  refined (refining moves `was_chosen` to the new version, so originals that
  are a refine's `source_recipe_id` count too). Live recipes only; `to_buy`
  lines skipped. Imported and hand-made recipes don't count. Wizard picks
  count first generations only (regenerates repeat the brief) with status
  done.
- **Page.** `GET /stock/shopping` (`stock/shopping.html`, `static/shopping.js`),
  grouped by category in stock-page order. Per row: *Got it*
  (`POST /stock/shopping/<id>/got`: `set_stock` True, or clears a staple flag)
  and × (`.../dismiss`). Both return an `undo_url`
  (`.../undo/got|dismiss`); Undo reloads. *Copy as text* joins the names with
  newlines: Clipboard API in a secure context, otherwise a hidden-textarea
  `execCommand("copy")`, so it works over plain http.
- **Stock page.** `p.shop-nudge` under the lead, only when `shop_count` > 0.
  Computed on each stock page load.
- **Used anything up?** The recipe route also builds `used_up_staples`: the
  recipe's linked active staples, minus ones already flagged. The sheet
  (`_sheet.html`) has a `[data-staples]` block with its own
  `[data-staple-picks]` row. `stock.bulk` passes staples in `ids` to
  `set_staples_used` (out → used, in → cleared, which is also its Undo) and
  returns them in `changed`. Bulk also accepts `source` and, from "in"
  sheets, `staples_bought` (staple lines a receipt or list matched), which
  clears their flags and isn't returned.
- **Search.** `search_catalogue` sorts `usual_ids()` (the regular rule) first,
  stable on name, before the limit. Applies to the stock and wizard searches.
- **For the HA phase.** `history.suggestions()` and `flagged_staple_ids()`
  are plain functions with no request dependency beyond the app context
  (`_ago` reads `APP_TIMEZONE`), ready for a sensor.
- **SW cache** v35.

Tested on a throwaway DB: add/remove history, remove+Undo folding to
nothing, a regular built from backdated events, three chosen AI recipes
(cooked around) and two wizard picks, a `to_buy` line not counted, used-up
from the recipe sheet (staple + non-staple) and its Undo, a receipt-style
confirm clearing a staple flag, dismiss + Undo, Got it + Undo, search
ordering, and the recipe page's two used-up lists. Screenshots at 390px of
the stock page, the suggestions page and the sheet; no JS errors. The
thresholds are a first guess: check the list against a copy of the prod DB
and tune the constants if it's noisy.
