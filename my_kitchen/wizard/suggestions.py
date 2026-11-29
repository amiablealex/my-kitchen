"""Deterministic recipe suggestions for the cook wizard (Phase 18).

Given the wizard's session state at the review step, find saved recipes the
household can cook RIGHT NOW that fit the brief. Pure DB + Python — NO LLM and
NO resolver call. This is the keystone payoff: every recipe's ingredient lines
are linked to the catalogue (recipe_ingredients.ingredient_id), so cookability
is a real structured check, not the old free-text guess.

A saved Recipe R is suggested iff ALL hold:
  * PROVENANCE — R is a chosen AI recipe (source='ai' AND was_chosen) OR any
    non-AI recipe (user / imported). The unchosen AI sibling was passed over by
    the household and is hidden from History, so it isn't suggested either.
  * MEAL-TYPE — R.meal_type == wizard meal_type (always set; defaults Dinner).
    An untagged recipe (meal_type NULL) makes no claim -> excluded.
  * CUISINE — if the wizard cuisine is the "Any"/Surprise sentinel or None, or
    the meal type is non-cuisine-bearing -> no cuisine constraint. Otherwise
    R.cuisine == wizard cuisine; untagged (NULL) -> excluded.
  * COOKABLE — every REQUIRED line (to_buy=False) is satisfiable from stock: an
    unlinked required line excludes R (can't confirm); a staple is assumed
    available; otherwise the linked ingredient must be in_stock AND is_active
    (retired -> excluded). to_buy lines are ignored: since 0.43.1 to_buy means
    optional (the dish can be made without it), in stock at generation or not.
  * MUST-USE — every wizard must-use ingredient id appears among R's linked
    ingredient ids.
  * LIVE — not archived (Phase 24).
  * ONE PER FAMILY (0.41.0) — every live version of a recipe with versions
    is a candidate (a cut-down v2 may be cookable when the newest isn't), but
    only one card shows per recipe: the main version if it qualifies, else
    the newest version that does. See versions.one_per_family.

NOT filtered by: time band (display-only badge), cooking-for / allergies /
preferences (the allergy machinery stays on the generate path), or servings.

Newest-first. Household-scale bank: the cheap columns (provenance, meal_type,
and cuisine when constrained) are SQL-filtered; cookability + must-use run in
Python for clarity.
"""

from sqlalchemy.orm import selectinload

from ..extensions import db
from ..models import Ingredient, Recipe, RecipeIngredient, SURPRISE_ME, meal_type_takes_cuisine
from ..versions import families, one_per_family


def _provenance(fams):
    """Chosen AI recipes, anything not from the AI, and (0.41.0) every version
    of a recipe with versions."""
    clause = [Recipe.source != "ai", Recipe.was_chosen.is_(True)]
    if fams:
        clause.append(Recipe.id.in_(list(fams)))
    return db.or_(*clause)


def _cuisine_constrained(meal_type, cuisine):
    """True when a concrete cuisine must match. The 'Any'/Surprise sentinel and
    None mean 'no preference'; a non-cuisine meal type carries no cuisine."""
    if cuisine is None or cuisine == SURPRISE_ME:
        return False
    return meal_type_takes_cuisine(meal_type)


def _is_cookable(recipe):
    """Every required (non-to_buy) line must be satisfiable from current stock.
    Unlinked required line -> not cookable (can't confirm). Staple -> assumed
    available. Otherwise the linked ingredient (or, 0.38.0, the line's "or"
    alternative) must be in stock and active — RecipeIngredient.satisfied.
    A recipe with no required lines is vacuously cookable (theoretical: legacy
    row-less recipes carry meal_type NULL and are already excluded upstream)."""
    for line in recipe.ingredients:
        if line.to_buy:
            continue  # optional extra — never blocks cookability
        if line.ingredient is None:
            return False  # required but unlinked — can't confirm
        if not line.satisfied:
            return False  # neither its link nor its "or" alternative is in (0.38.0)
    return True


def _covers_must_use(recipe, must_use_ids):
    """Every must-use id appears among the recipe's linked ingredient ids."""
    if not must_use_ids:
        return True
    # A line's link and its "or" alternative count (0.38.0), and so does any
    # kind of a general one (0.39.0): a "pasta" recipe can use the fusilli.
    linked = set()
    for li in recipe.ingredients:
        for ing in (li.ingredient, li.alt_ingredient):
            if ing is not None:
                linked.add(ing.id)
                linked.update(k.id for k in ing.kinds)
    return set(must_use_ids).issubset(linked)


def suggest_recipes(meal_type, cuisine, must_use_ids, limit=None):
    """Saved recipes the household can cook now that fit the brief, newest-first.
    Pure DB + Python; no LLM, no resolver. `meal_type` is always set (the wizard
    defaults Dinner); `cuisine` may be a real cuisine, the Surprise sentinel, or
    None; `must_use_ids` is the wizard's selected_ingredient_ids (may be empty)."""
    fams = families()
    q = Recipe.query.filter(
        _provenance(fams),
        Recipe.live(),
        Recipe.meal_type == meal_type,
    )
    if _cuisine_constrained(meal_type, cuisine):
        q = q.filter(Recipe.cuisine == cuisine)
    q = q.order_by(Recipe.created_at.desc(), Recipe.id.desc())

    out = [r for r in q.all() if _covers_must_use(r, must_use_ids) and _is_cookable(r)]
    out = one_per_family(out, fams)
    return out[:limit] if limit is not None else out


def cookable_now():
    """Every saved recipe the household could cook right now, newest-first —
    the home page's quiet "you could make" line (Phase 31). Same provenance,
    archive and cookability rules as suggest_recipes, but NO meal-type, cuisine
    or must-use constraint: the home page has no brief. Recipes with no
    structured lines (legacy, pre-keystone) are skipped rather than counted as
    vacuously cookable. Lines + their ingredients are eager-loaded, since this
    walks the whole bank on every home page load."""
    fams = families()
    q = (
        Recipe.query
        .filter(_provenance(fams), Recipe.live())
        .options(selectinload(Recipe.ingredients).selectinload(RecipeIngredient.ingredient)
                 .selectinload(Ingredient.kinds),
                 selectinload(Recipe.ingredients).selectinload(RecipeIngredient.alt_ingredient)
                 .selectinload(Ingredient.kinds))
        .order_by(Recipe.created_at.desc(), Recipe.id.desc())
    )
    return one_per_family([r for r in q.all() if r.ingredients and _is_cookable(r)], fams)
