import threading

from ..extensions import db
from ..models import (
    Ingredient, Equipment, Generation, Recipe, RecipeIngredient, User,
    DEFAULT_MEAL_TYPE, meal_type_takes_cuisine, recipe_cuisine_from,
    SPECIAL_REQUEST_MAX_CHARS,
)
from .prompt import (
    SYSTEM_PROMPT, REFINE_SYSTEM_PROMPT, build_user_prompt, build_refine_prompt,
)
from .schema import extract_json, validate_and_normalize
from .providers import get_provider, ProviderError
from .seeds import pick_seed_for
from ..versions import family_of, reseat_main
# Deterministic free-text -> catalogue resolver (Phase 3a), wired into the write
# path here in 3b. build_index is built ONCE per generation and reused; the index
# is plain data (no ORM objects), so it's safe to use across both recipes.
from ..resolver import build_index, resolve_line
from ..resolver.db import load_catalogue
from ..resolver.aliases import ALIASES

MAX_ATTEMPTS = 2  # initial call + one retry on malformed output, per the spec

def default_user_id():
    u = User.query.first()
    return u.id if u else None


def _text_or_none(value):
    """Store an AI ingredient amount/unit verbatim as text. The model emits
    `amount` untouched — it may be a number (2), a string ("a splash", "½"), or
    empty — so we stringify and treat empty/whitespace as NULL. `unit` is already
    a (possibly empty) string. raw_text carries the full display string anyway;
    this just keeps the structured columns faithful without a numeric type that
    would reject non-numeric amounts."""
    if value is None:
        return None
    s = str(value).strip()
    return s or None


def _is_truncated(finish_reason):
    """True when the model stopped because it hit the token ceiling. Handles
    Anthropic 'max_tokens' and Gemini 'FinishReason.MAX_TOKENS' shapes."""
    s = str(finish_reason).lower()
    return "max_token" in s or "length" in s


def _add_usage(gen, usage):
    """Accumulate one call's token usage onto the Generation row."""
    if not usage:
        return
    gen.input_tokens = (gen.input_tokens or 0) + int(usage.get("input") or 0)
    gen.output_tokens = (gen.output_tokens or 0) + int(usage.get("output") or 0)


def combined_dietary(user_ids):
    """Union of the selected users' dietary tags, de-duplicated, split into
    (allergies, avoid, preferences) name lists. The single source of truth for the
    dietary split — used both by the review screen and the brief.

    An unrecognised type falls into preferences, which is what the pre-0.22.0
    two-way split did with everything that wasn't an allergy — so a hand-edited
    or future value degrades to a soft steer rather than vanishing from the brief.
    """
    buckets = {"allergy": [], "avoid": [], "preference": []}
    if not user_ids:
        return [], [], []
    users = User.query.filter(User.id.in_(user_ids)).all()
    seen = set()
    for u in users:
        for tag in u.dietary_tags:
            key = (tag.type, tag.name.lower())
            if key in seen:
                continue
            seen.add(key)
            buckets.get(tag.type, buckets["preference"]).append(tag.name)
    return (
        sorted(buckets["allergy"]),
        sorted(buckets["avoid"]),
        sorted(buckets["preference"]),
    )


def recent_recipe_titles(limit):
    """The most recent recipe titles across the whole household, de-duplicated
    case-insensitively, newest first. Feeds the anti-repetition steer. Both
    recipes of each generation count (either could be cooked again)."""
    if not limit or limit <= 0:
        return []
    rows = (
        Recipe.query
        .order_by(Recipe.created_at.desc(), Recipe.id.desc())
        .limit(limit * 4)  # over-fetch so de-dup still yields up to `limit`
        .all()
    )
    seen, titles = set(), []
    for r in rows:
        key = (r.title or "").strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        titles.append(r.title)
        if len(titles) >= limit:
            break
    return titles


def clean_special_request(text):
    """Normalise the free-text steer: collapse whitespace, strip the prompt's
    fence markers (so it can't close its own fence), cap the length. Returns
    None when nothing is left."""
    if not text:
        return None
    s = " ".join(str(text).replace("<<<", "").replace(">>>", "").split())
    return s[:SPECIAL_REQUEST_MAX_CHARS].strip() or None


def build_brief(wizard_state, time_label, app_config):
    # MUST-USE: the wizard-selected ingredients, with notes. Retired items are
    # dropped (a retired ingredient shouldn't appear anywhere); an out-of-stock
    # selection is KEPT — an explicit choice wins over its stock state.
    selected_ids = wizard_state.get("selected_ingredient_ids") or []
    must_use, must_use_ids = [], set()
    if selected_ids:
        rows = (
            Ingredient.query
            .filter(Ingredient.id.in_(selected_ids), Ingredient.is_active.is_(True))
            .all()
        )
        must_use = [{"name": r.name, "note": r.note} for r in rows]
        must_use_ids = {r.id for r in rows}

    # AVAILABLE: everything else in stock (active, non-staple) that ISN'T already
    # must-use — passed every time so the model can round out the meal. This is
    # the key change: previously only the selected items were fed.
    available_rows = Ingredient.query.filter_by(
        in_stock=True, is_staple=False, is_active=True
    ).all()
    available = [
        {"name": r.name, "note": r.note}
        for r in available_rows if r.id not in must_use_ids
    ]

    # STAPLES: active staples, assumed available and used freely.
    #
    # No in_stock filter (fixed Phase 20). "Assumed always available" IS the
    # definition of a staple — and staples are excluded from /stock, so there was
    # no UI to set the flag they were being filtered on. The toggle in Manage
    # doesn't set it and new ingredients default to False, so a staple added the
    # obvious way was silently invisible to the model. suggestions.py already got
    # this right (`_is_cookable` skips staples outright); this aligns the brief
    # with it, so both halves of the app agree on what "staple" means.
    #
    # Must-use wins: a staple the user explicitly selected is dropped from this
    # tier so the brief can't both mandate it and list it as free-to-use filler.
    staples = [
        r.name for r in Ingredient.query.filter_by(
            is_staple=True, is_active=True
        ).all()
        if r.id not in must_use_ids
    ]

    # EQUIPMENT: only what's currently available (is_available = true).
    equipment = [
        e.name for e in Equipment.query.filter_by(is_available=True)
        .order_by(db.func.lower(Equipment.name)).all()
    ]

    cooking_for_ids = wizard_state.get("cooking_for_user_ids") or []
    guest_count = int(wizard_state.get("guest_count") or 0)
    allergies, avoid, preferences = combined_dietary(cooking_for_ids)

    # Meal type (Phase 11) + defensive cuisine suppression. The wizard's step-2
    # POST already nulls cuisine for non-cuisine meal types; we re-assert it here
    # so the brief is correct even if the session value is stale. The server is
    # authoritative — the wizard's JS show/hide is cosmetic only.
    meal_type = wizard_state.get("meal_type", DEFAULT_MEAL_TYPE)
    cuisine = wizard_state.get("cuisine", "Surprise me")
    if not meal_type_takes_cuisine(meal_type):
        cuisine = None

    # Special request (Phase 25). Already cleaned at the route; re-asserted
    # here. When present it suppresses the creative seed — a random regional
    # angle on recipe 1 would pull against "make it traditional" exactly the way
    # 0.17's regional nudges pulled against a chosen cuisine.
    special_request = clean_special_request(wizard_state.get("special_request"))

    return {
        "must_use": must_use,
        "available": available,
        "staples": staples,
        "equipment": equipment,
        "meal_type": meal_type,
        "cuisine": cuisine,
        "time_band": wizard_state.get("time_band", "quick"),
        "time_label": time_label,
        "servings": len(cooking_for_ids) + guest_count,
        "cooking_for_user_ids": cooking_for_ids,
        "guest_count": guest_count,
        "allergies": allergies,
        "avoid": avoid,
        "preferences": preferences,
        "recent_titles": recent_recipe_titles(
            int(app_config.get("LLM_RECENT_TITLES_N", 10))
        ),
        "special_request": special_request,
        "creative_seed": None if special_request else pick_seed_for(meal_type, cuisine),
    }


def state_from_generation(gen):
    """Rebuild the wizard state a generation was made from (Phase 26), so a
    regenerate or refine doesn't depend on the wizard session still existing.
    Stock is read fresh by build_brief — deliberately current, not snapshotted."""
    return {
        "selected_ingredient_ids": gen.selected_ingredient_ids or [],
        "meal_type": gen.meal_type or DEFAULT_MEAL_TYPE,
        "cuisine": gen.cuisine,
        "time_band": gen.time_band or "quick",
        "cooking_for_user_ids": gen.cooking_for_user_ids or [],
        "guest_count": gen.guest_count or 0,
        "special_request": gen.special_request,
    }


def regenerate_round(gen):
    """How many regenerates deep this generation is (0 for a wizard original)."""
    n, seen = 0, set()
    while gen is not None and gen.kind == "regenerate" and gen.id not in seen:
        seen.add(gen.id)
        n += 1
        gen = db.session.get(Generation, gen.parent_generation_id) if gen.parent_generation_id else None
    return n


def _chain_titles(gen):
    """Every recipe title the cook has passed on in this regenerate chain."""
    titles, seen = [], set()
    while gen is not None and gen.id not in seen:
        seen.add(gen.id)
        titles.extend(r.title for r in gen.recipes)
        gen = db.session.get(Generation, gen.parent_generation_id) if gen.parent_generation_id else None
    return titles


def start_regeneration(app, parent, special_request, time_label, user_id):
    """"Neither — try again" (Phase 26): a new generation from the parent's
    brief, with the (possibly edited) request and every title passed on so far."""
    state = state_from_generation(parent)
    state["special_request"] = special_request
    return start_generation(app, state, time_label, user_id=user_id,
                            kind="regenerate", parent_generation_id=parent.id,
                            rejected_titles=_chain_titles(parent))


def recipe_to_contract(recipe):
    """A saved recipe back in the §5.2 output shape — what the refine prompt
    shows the model as the current recipe."""
    if recipe.ingredients:
        ingredients = [{"item": ri.raw_text, "amount": ri.amount or "", "unit": ri.unit or "",
                        "optional": bool(ri.to_buy)} for ri in recipe.ingredients]
    else:
        ingredients = [{"item": i.get("item", ""), "amount": i.get("amount", ""),
                        "unit": i.get("unit", ""), "optional": bool(i.get("to_buy"))}
                       for i in (recipe.ingredients_json or [])]
    return {
        "title": recipe.title, "blurb": recipe.blurb, "intro": recipe.intro,
        "servings": recipe.servings, "ingredients": ingredients,
        "prep": recipe.prep_steps_json or [], "cook": recipe.cook_steps_json or [],
        "tips": recipe.tips_json or [],
    }


def start_refine(app, source, instruction, time_label, user_id, stick_to_stock=True):
    """Refine (Phase 26): one revised version of `source`. Same job machinery as
    generation (status row, thread, poll, resolver); the job supersedes the
    source on success. Dietary context comes from the source generation's
    cooking-for list, with current tags; must-use is empty by design.

    0.41.0: `source` can be any live version (a family can branch), and
    `stick_to_stock` is the "Stick to what's in stock" box. When ticked, the
    prompt also names the source's required lines that aren't in stock now, so
    they're kept rather than quietly dropped (and replaced only on request).

    0.42.0: a hand-made or imported recipe has no generation. Its brief comes
    from the recipe's own tags, and its dietary context is every active
    household member's allergies and dislikes (as @kitchen uses), with diet
    preferences left out; the prompt says those lists only stop additions.
    The household's ids are stored as the refine's cooking-for, so the new
    version's allergy note works as it does for any AI recipe."""
    gen0 = source.generation
    if gen0 is not None:
        state = state_from_generation(gen0)
    else:
        state = {
            "meal_type": source.meal_type or DEFAULT_MEAL_TYPE,
            "cuisine": source.cuisine,
            "time_band": source.time_band or "relaxed",
            "cooking_for_user_ids": [u.id for u in User.query.filter_by(is_active=True)
                                     .order_by(User.id).all()],
            "guest_count": 0,
        }
    state["selected_ingredient_ids"] = []
    state["special_request"] = None
    state["meal_type"] = source.meal_type or state["meal_type"]
    brief = build_brief(state, time_label, app.config)
    if gen0 is None:
        brief["preferences"] = []
    brief["servings"] = source.servings or brief["servings"]
    missing = [ri.raw_text for ri in source.ingredients
               if not ri.to_buy and ri.ingredient is not None and not ri.satisfied]
    user_prompt = build_refine_prompt(brief, recipe_to_contract(source), instruction,
                                      stick_to_stock=stick_to_stock, missing=missing,
                                      household_recipe=gen0 is None)

    gen = Generation(
        created_by_user_id=user_id, kind="refine",
        source_recipe_id=source.id, instruction=instruction,
        cuisine=gen0.cuisine if gen0 is not None else source.cuisine,
        meal_type=state["meal_type"],
        time_band=source.time_band or state["time_band"], servings=brief["servings"],
        cooking_for_user_ids=state["cooking_for_user_ids"] or [],
        guest_count=state["guest_count"] or 0, selected_ingredient_ids=[],
        raw_prompt=user_prompt, status="running",
    )
    db.session.add(gen)
    db.session.commit()
    threading.Thread(target=_run_generation_job,
                     args=(app, gen.id, user_prompt, brief, "refine"),
                     daemon=True).start()
    return gen.id


def start_generation(app, wizard_state, time_label, user_id=None, kind=None,
                     parent_generation_id=None, rejected_titles=None):
    """Synchronous starter — runs INSIDE the request. Does only fast, reliable
    work: build the brief (DB reads) + user_prompt (string assembly), create the
    Generation row as status="running", commit, then hand the slow/fallible part
    (the LLM call) to a background daemon thread. Returns the new generation_id.

    The brief is built ONCE here and passed to the thread, so the stored
    creative_seed matches what's actually used and stock is read at click time
    (rebuilding it in the thread would re-roll the seed and re-read stock).

    `app` is the real application object (current_app._get_current_object() from
    the caller), passed so the thread can push its own app context — never rely
    on current_app / the request session across the thread boundary.
    """
    brief = build_brief(wizard_state, time_label, app.config)
    if rejected_titles:
        brief["rejected_titles"] = rejected_titles
    user_prompt = build_user_prompt(brief)

    gen = Generation(
        created_by_user_id=user_id,
        kind=kind,
        parent_generation_id=parent_generation_id,
        cuisine=brief["cuisine"],
        meal_type=brief["meal_type"],
        time_band=brief["time_band"],
        servings=brief["servings"],
        cooking_for_user_ids=brief["cooking_for_user_ids"],
        guest_count=brief["guest_count"],
        selected_ingredient_ids=wizard_state.get("selected_ingredient_ids") or [],
        creative_seed=brief["creative_seed"],
        special_request=brief["special_request"],
        raw_prompt=user_prompt,
        status="running",
    )
    db.session.add(gen)
    db.session.commit()  # assigns gen.id and makes the running row visible to polls
    generation_id = gen.id

    # Pass only primitives across the boundary: the app object, the row id, the
    # prompt string, and the plain-data brief dict. NO ORM objects, NO request
    # session. The thread re-queries the row by id inside its own context.
    thread = threading.Thread(
        target=_run_generation_job,
        args=(app, generation_id, user_prompt, brief, "generate"),
        daemon=True,
    )
    thread.start()
    return generation_id


def _run_generation_job(app, generation_id, user_prompt, brief, mode="generate"):
    """Background thread body — runs OUTSIDE any request. Pushes its own app
    context, uses a FRESH db session, re-queries the Generation by id, and runs
    only the genuinely slow/fallible part: provider call -> retry-once loop ->
    validate/normalize -> write the two Recipe rows -> set status. Recipes and
    status="done" are written in ONE commit, so a poll on the *other* gunicorn
    worker never sees "done" before the recipes exist. Session is cleaned up in
    a finally so the thread leaves no connection behind.
    """
    with app.app_context():
        try:
            gen = db.session.get(Generation, generation_id)
            if gen is None:
                return  # row vanished (deleted mid-flight) — nothing to do

            try:
                provider = get_provider(app.config)
            except ProviderError as e:
                gen.model = app.config.get("LLM_PROVIDER", "")
                gen.error = str(e)
                gen.status = "error"
                db.session.commit()
                return

            gen.model = f"{provider.name}:{provider.model}"
            refine = mode == "refine"

            last_error, last_raw, normalized = None, None, None
            for attempt in range(1, MAX_ATTEMPTS + 1):
                try:
                    try:
                        last_raw = provider.generate(
                            REFINE_SYSTEM_PROMPT if refine else SYSTEM_PROMPT,
                            user_prompt, brief=brief)
                    finally:
                        # Count every attempt's tokens (a retry is a second paid
                        # call). Set on the row now so whichever commit follows —
                        # success or any error branch — records it.
                        _add_usage(gen, getattr(provider, "last_usage", None))
                    finish = getattr(provider, "last_finish_reason", None)
                    if finish is not None and _is_truncated(finish):
                        # Output hit the token ceiling — retrying won't help; the
                        # recipe is just longer than max_tokens allows. Fail
                        # honestly instead of letting the half-finished JSON
                        # surface as a parser error.
                        last_error = (
                            "The recipes came back longer than the current limit "
                            "and got cut off. Try again, or raise LLM_MAX_TOKENS."
                        )
                        break
                    normalized = validate_and_normalize(extract_json(last_raw),
                                                        count=1 if refine else 2)
                    break
                except ProviderError as e:
                    last_error = f"Provider error: {e}"
                    break  # don't retry a hard API/key error
                except ValueError as e:
                    last_error = f"Malformed output (attempt {attempt}): {e}"
                    continue  # retry on bad JSON / schema
                except Exception as e:  # last-resort safety net
                    last_error = f"Unexpected generation error (attempt {attempt}): {e}"
                    break

            if normalized is None:
                gen.error = last_error or "Generation failed."
                gen.status = "error"
                db.session.commit()
                return

            # Build the resolver index ONCE for this generation, before the recipe
            # loop. load_catalogue() hits the DB (active ingredients incl. staples,
            # excl. retired); building the index per-ingredient would be needlessly
            # slow. It's plain data, reused for both recipes. Runs inside this
            # thread's app context + session (Phase 12), which load_catalogue()
            # needs — already established here. Generation stays SEALED: this is a
            # strictly post-hoc pass over the model's free-text output.
            index = build_index(load_catalogue(), ALIASES)

            source = gen.source_recipe if refine else None
            # 0.43.1: a must-use selection is never optional, whatever the model
            # says — otherwise a recipe built around it could be suggested when
            # it isn't in stock. Checked against the resolved link, before the
            # recipe is written, so ingredients_json and the rows agree.
            must_use_ids = set(gen.selected_ingredient_ids or [])
            for r in normalized:
                resolved = []
                for ing in r["ingredients"]:
                    result, alt = resolve_line(ing.get("item", ""), index)   # alt: "X or Y" (0.38.0)
                    if ing.get("to_buy") and must_use_ids and (
                            result.ingredient_id in must_use_ids
                            or alt.ingredient_id in must_use_ids):
                        ing["to_buy"] = False
                    resolved.append((ing, result, alt))
                recipe = Recipe(
                    generation_id=gen.id,
                    title=r["title"],
                    blurb=r["blurb"],
                    intro=r["intro"],
                    servings=r["servings"] or brief["servings"],
                    ingredients_json=r["ingredients"],  # unchanged — still the display source this phase
                    prep_steps_json=r["prep"],
                    cook_steps_json=r["cook"],
                    tips_json=r["tips"],
                    raw_response=last_raw,
                    # Keystone meta (Phase 3b): provenance + forward-copied fields so
                    # post-3b recipes are suggestion-ready.
                    source="ai",
                    meal_type=gen.meal_type,
                    cuisine=recipe_cuisine_from(gen.cuisine),
                    time_band=gen.time_band,
                    created_by_user_id=gen.created_by_user_id,
                )
                if source is not None:
                    # Refine (Phase 26): the new version inherits the source's
                    # (possibly hand-edited) tags and takes over as the chosen
                    # recipe — the source drops out of History and suggestions
                    # but stays reachable through the version trail.
                    recipe.meal_type = source.meal_type
                    recipe.cuisine = source.cuisine
                    recipe.time_band = source.time_band
                    recipe.was_chosen = True
                    # 0.42.0: keep the credit: a version of an imported (or
                    # noted) recipe says where the original came from.
                    recipe.source_url = source.source_url
                    recipe.source_note = source.source_note
                # Each free-text ingredient was resolved to a catalogue id above;
                # write a structured recipe_ingredients row. Resolve the `item`
                # STRING only; amount/unit/to_buy/position are preserved verbatim.
                # Optional (to_buy) items are resolved too — optional means the
                # dish can be made without it, not off-catalogue, so most still
                # link. Unmatched -> ingredient_id None (degrades gracefully).
                # Appended via the relationship so the rows land in the SAME
                # atomic commit as the recipe + status="done" below — a poll on
                # the other gunicorn worker never sees a half-linked recipe.
                for position, (ing, result, alt) in enumerate(resolved):
                    recipe.ingredients.append(RecipeIngredient(
                        raw_text=ing.get("item", ""),
                        amount=_text_or_none(ing.get("amount")),
                        unit=_text_or_none(ing.get("unit")),
                        to_buy=bool(ing.get("to_buy", False)),
                        position=position,
                        ingredient_id=result.ingredient_id,
                        alt_ingredient_id=alt.ingredient_id,
                    ))
                db.session.add(recipe)
            gen.status = "done"
            if source is not None:
                # 0.41.0: the newest version becomes the family's main one, and
                # every other version stops being "chosen" (not just the source,
                # since it may have been made from an older version).
                db.session.flush()
                reseat_main(family_of(source))
            db.session.commit()  # recipes + recipe_ingredients + status="done" land together, atomically
        except Exception as e:
            # Truly unexpected (e.g. a DB error mid-write). Roll back the broken
            # transaction, then record the failure on a freshly-fetched row.
            db.session.rollback()
            try:
                gen = db.session.get(Generation, generation_id)
                if gen is not None:
                    gen.error = f"Unexpected generation error: {e}"
                    gen.status = "error"
                    db.session.commit()
            except Exception:
                db.session.rollback()
        finally:
            db.session.remove()
