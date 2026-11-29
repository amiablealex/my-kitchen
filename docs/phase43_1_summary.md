# 0.43.1 — Optional by role, not by stock

## The problem
`to_buy` was set by the AI to mean "not in stock right now", but everything
that reads it (the suggestions query, `cookable_now()`, the recipe page's
stock marks and "(optional extra)" label, the unlinked note, the recipe form's
"optional extra" box) treats it as "the dish can be made without this". A
recipe generated with a well-stocked kitchen had no optional lines, so once a
garnish ran out it stopped being suggested, though it was still cookable.

## The change
One flag, one meaning: **optional = the dish can be made without it**, judged
by the ingredient's role, whether or not it's in stock. No schema change: the
column keeps the name `to_buy` (a rename would touch ~100 references for no
behaviour gain); `RecipeIngredient.to_buy` carries a comment saying so.

- **Prompt (sealed path reopened).** The contract key is now `"optional"`
  (a `to_buy` key on an in-stock garnish would read as wrong to the model).
  The rule: optional only if the dish is still recognisably the same and still
  good without it; never a must-use item, the hero, an aromatic base, the body
  of a sauce, or anything the method needs; at most three per recipe; when in
  doubt, not optional; steps using an optional item are worded to work without
  it. The "at most two items from outside the kitchen" rule stays, and those
  must be optional. Refine addendum and the free-rein line updated to match
  (free rein lifts the two-extras limit; optional is still by role).
- **Schema.** `_normalize_ingredient` reads `optional` (falling back to
  `to_buy`) and stores it as `to_buy`. `recipe_to_contract` sends `optional`
  to the refine prompt, for row-backed and legacy JSON recipes alike.
- **Server override.** In `_run_generation_job`, lines are resolved before the
  recipe is built; a line linked (main or "or" link) to a must-use selection
  is forced required, so `ingredients_json` and the rows agree.
- **Eval.** `max_to_buy` replaced by `max_optional` (default 3, golden asserts
  dropped to use it); new hard check "must-use never optional"; an info line
  lists each recipe's optional lines, marking those from outside the kitchen,
  so over-tagging can be eyeballed.
- Mock provider, model/suggestions/report comments updated.

## Not changed
Display label ("(optional extra)"), recipe form, suggestions query, stock
marks: they already read the flag as "optional". The importer prompt doesn't
tag optional lines; the review form's box covers it. No backfill: saved AI
recipes keep their lines as they were.

## Verification
- `render_prompts.py` diff: golden briefs byte-identical; refines differ only
  in the `to_buy` → `optional` key and the free-rein line. (System prompt
  changes aren't rendered by that script.)
- Mock eval runs; the new must-use check correctly fails the mock on
  seabass_quick (mock isn't constraint-aware).
- Mock end-to-end: a must-use spring onion the mock marked optional was saved
  as required.
- To do on the Pi: `flask eval-recipes` against Gemini, and eyeball the
  optional-lines info for over-tagging.
