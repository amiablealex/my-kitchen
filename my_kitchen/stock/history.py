"""Stock history and "Worth picking up" (0.43.0).

Stock stays a yes/no on each ingredient. This module keeps its history
(StockEvent rows) and reads it back to answer one question: what are you out
of that you'd probably want on your shopping list? No AI involved.

An active, non-staple ingredient that's out of stock is suggested when any of
these hold, and you haven't said "Not this time" since it last ran out:
  - it ran out in the last RECENT_DAYS (long enough to survive a fortnightly
    shop that slips a few days; it drops off as soon as it's back in);
  - you usually have it: stocked on REGULAR_MIN_DAYS separate days in the
    last REGULAR_DAYS (needs a few weeks of history before it says much);
  - you cook around it: linked in COOKED_MIN_RECIPES chosen AI recipes, or
    picked as a must-use in PICKED_MIN wizard briefs, in the last
    COOKED_DAYS. AI recipes are only built from what's in stock, so this is
    evidence you had it and used it, and it works from day one. Imported and
    hand-made recipes don't count (a recipe that calls for saffron says
    nothing about whether you ever had any), nor do lines the AI marked to
    buy.
A general ingredient (Pasta) isn't suggested while one of its kinds
(Fusilli) is on hand. A staple is suggested only when someone has marked it
used up and it hasn't been cleared since.

suggestions() is a plain function on purpose: the Home Assistant phase can
read the same list for a sensor without touching the page.
"""
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from flask import current_app, has_request_context
from flask_login import current_user

from ..extensions import db
from ..models import Category, Generation, Ingredient, Recipe, RecipeIngredient, StockEvent

RECENT_DAYS = 21
REGULAR_DAYS = 120
REGULAR_MIN_DAYS = 3
COOKED_DAYS = 120
COOKED_MIN_RECIPES = 3
PICKED_MIN = 2

# A change and its opposite inside this window are an Undo (or a slip), and
# cancel out instead of both being kept.
UNDO_MINUTES = 10
OPPOSITE = {"in": "out", "out": "in", "used": "cleared", "cleared": "used"}


def _now():
    """Naive UTC, matching what SQLite hands back."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _naive(dt):
    return dt.replace(tzinfo=None) if dt is not None and dt.tzinfo is not None else dt


def _user_id():
    if has_request_context() and current_user and current_user.is_authenticated:
        return current_user.id
    return None


# ------------------------------------------------------------------ writing

def record(ingredient_id, kind, source=None):
    """Log one change. If the ingredient's last event is the opposite change
    and only minutes old, delete that instead: Undo leaves no trace. The
    caller commits."""
    now = _now()
    last = (StockEvent.query.filter_by(ingredient_id=ingredient_id)
            .order_by(StockEvent.created_at.desc(), StockEvent.id.desc()).first())
    if (last is not None and last.kind == OPPOSITE.get(kind)
            and now - _naive(last.created_at) <= timedelta(minutes=UNDO_MINUTES)):
        db.session.delete(last)
        return None
    ev = StockEvent(ingredient_id=ingredient_id, kind=kind, source=source,
                    user_id=_user_id(), created_at=now)
    db.session.add(ev)
    return ev


def _latest_times(kinds, ids=None):
    """{(ingredient_id, kind): newest time} for the given kinds."""
    q = (db.session.query(StockEvent.ingredient_id, StockEvent.kind,
                          db.func.max(StockEvent.created_at))
         .filter(StockEvent.kind.in_(kinds)))
    if ids is not None:
        q = q.filter(StockEvent.ingredient_id.in_(ids))
    return {(i, k): _naive(t) for i, k, t in q.group_by(StockEvent.ingredient_id, StockEvent.kind)}


def _is_flagged(latest, ingredient_id):
    used = latest.get((ingredient_id, "used"))
    cleared = latest.get((ingredient_id, "cleared"))
    return used is not None and (cleared is None or used > cleared)


def flagged_staple_ids(ids=None):
    latest = _latest_times(("used", "cleared"), ids)
    return {i for (i, _k) in latest if _is_flagged(latest, i)}


def set_staples_used(ids, used, source=None):
    """Mark active staples used up (used=True) or clear the flag (False).
    Staples stay staples: this only puts them on, or takes them off, the
    suggestions list. Returns the ids that changed. The caller commits."""
    if not ids:
        return []
    staples = [i for (i,) in db.session.query(Ingredient.id).filter(
        Ingredient.id.in_(ids), Ingredient.is_staple.is_(True), Ingredient.is_active.is_(True))]
    flagged = flagged_staple_ids(staples)
    changed = [i for i in staples if (i in flagged) != used]
    for i in changed:
        record(i, "used" if used else "cleared", source)
    return changed


def dismiss(ingredient_id):
    """"Not this time": hidden until it next runs out (or, for a staple,
    the flag is simply cleared)."""
    ing = db.session.get(Ingredient, ingredient_id)
    if ing is not None and ing.is_staple:
        return set_staples_used([ingredient_id], False, "shopping")
    record(ingredient_id, "dismissed", "shopping")
    return [ingredient_id]


def undismiss(ingredient_id):
    """Undo a "Not this time" made in the last few minutes."""
    ing = db.session.get(Ingredient, ingredient_id)
    if ing is not None and ing.is_staple:
        return set_staples_used([ingredient_id], True, "undo")
    last = (StockEvent.query.filter_by(ingredient_id=ingredient_id, kind="dismissed")
            .order_by(StockEvent.created_at.desc(), StockEvent.id.desc()).first())
    if last is not None and _now() - _naive(last.created_at) <= timedelta(minutes=UNDO_MINUTES):
        db.session.delete(last)
        return [ingredient_id]
    return []


# ------------------------------------------------------------------ reading

def _restock_days(since):
    """{ingredient_id: separate days it was stocked since `since`}."""
    days = defaultdict(set)
    rows = (db.session.query(StockEvent.ingredient_id, StockEvent.created_at)
            .filter(StockEvent.kind == "in", StockEvent.created_at >= since))
    for i, at in rows:
        days[i].add(_naive(at).date())
    return {i: len(d) for i, d in days.items()}


def usual_ids(now=None):
    """Ingredients you usually have in (the "regular" rule)."""
    now = now or _now()
    return {i for i, n in _restock_days(now - timedelta(days=REGULAR_DAYS)).items()
            if n >= REGULAR_MIN_DAYS}


_PLAIN_GENERATION = db.or_(Generation.kind.is_(None), Generation.kind.in_(("generate", "regenerate")))


def _cooked_counts(since):
    """{ingredient_id: chosen AI recipes since `since` that link it}. A recipe
    counts if it came from a plain wizard generation (built from stock) and
    was chosen, or was chosen and later refined (refining moves "chosen" to
    the new version). Archived recipes and to-buy lines don't count."""
    refined = {sid for (sid,) in db.session.query(Generation.source_recipe_id).filter(
        Generation.kind == "refine", Generation.source_recipe_id.isnot(None))}
    rows = (db.session.query(Recipe.id, Recipe.was_chosen,
                             RecipeIngredient.ingredient_id, RecipeIngredient.alt_ingredient_id)
            .join(RecipeIngredient, RecipeIngredient.recipe_id == Recipe.id)
            .join(Generation, Recipe.generation_id == Generation.id)
            .filter(Recipe.source == "ai", Recipe.live(), Recipe.created_at >= since,
                    RecipeIngredient.to_buy.is_(False), _PLAIN_GENERATION))
    recipes = defaultdict(set)
    for rid, chosen, main, alt in rows:
        if not (chosen or rid in refined):
            continue
        for i in (main, alt):
            if i is not None:
                recipes[i].add(rid)
    return {i: len(r) for i, r in recipes.items()}


def _picked_counts(since):
    """{ingredient_id: wizard briefs since `since` that picked it to use}.
    Regenerates repeat their parent's brief, so only first generations
    count."""
    counts = Counter()
    rows = (db.session.query(Generation.selected_ingredient_ids)
            .filter(Generation.created_at >= since, Generation.status == "done",
                    db.or_(Generation.kind.is_(None), Generation.kind == "generate")))
    for (ids,) in rows:
        for i in set(ids or []):
            if isinstance(i, int):
                counts[i] += 1
    return counts


def _ago(at, now):
    """"today" / "yesterday" / "5 days ago", in the household's timezone."""
    tz = ZoneInfo(current_app.config.get("APP_TIMEZONE") or "UTC")
    utc = timezone.utc
    days = ((now.replace(tzinfo=utc).astimezone(tz).date())
            - (at.replace(tzinfo=utc).astimezone(tz).date())).days
    if days <= 0:
        return "today"
    if days == 1:
        return "yesterday"
    return f"{days} days ago"


def suggestions(now=None):
    """Everything worth picking up, as [{ingredient, staple, reason}],
    alphabetical. reason is one short line saying why it's there."""
    now = now or _now()
    ings = Ingredient.query.filter_by(is_active=True).all()
    latest = _latest_times(("out", "dismissed", "used", "cleared"))
    restocks = _restock_days(now - timedelta(days=REGULAR_DAYS))
    cooked = _cooked_counts(now - timedelta(days=COOKED_DAYS))
    picked = _picked_counts(now - timedelta(days=COOKED_DAYS))
    # General ones with a kind on hand (Pasta, while there's Fusilli).
    covered = {k.parent_id for k in ings if k.parent_id is not None and k.on_hand}
    recent_since = now - timedelta(days=RECENT_DAYS)

    out = []
    for ing in ings:
        if ing.is_staple:
            if _is_flagged(latest, ing.id):
                out.append({"ingredient": ing, "staple": True,
                            "reason": "Staple · used up " + _ago(latest[(ing.id, "used")], now)})
            continue
        if ing.in_stock or ing.id in covered:
            continue
        ran_out = latest.get((ing.id, "out"))
        dismissed = latest.get((ing.id, "dismissed"))
        if dismissed is not None and (ran_out is None or dismissed > ran_out):
            continue
        reasons = []
        if ran_out is not None and ran_out >= recent_since:
            reasons.append("Ran out " + _ago(ran_out, now))
        if restocks.get(ing.id, 0) >= REGULAR_MIN_DAYS:
            reasons.append("You usually have this")
        if cooked.get(ing.id, 0) >= COOKED_MIN_RECIPES:
            reasons.append(f"In {cooked[ing.id]} of your recent recipes")
        elif picked.get(ing.id, 0) >= PICKED_MIN:
            reasons.append(f"Picked to cook with {picked[ing.id]} times")
        if reasons:
            out.append({"ingredient": ing, "staple": False, "reason": " · ".join(reasons[:2])})
    out.sort(key=lambda s: s["ingredient"].name.lower())
    return out


def grouped(items):
    """[(category, [suggestion])] in the stock page's category order."""
    by_cat = defaultdict(list)
    for s in items:
        by_cat[s["ingredient"].category_id].append(s)
    return [(c, by_cat[c.id]) for c in Category.query.order_by(*Category.ordering()).all()
            if c.id in by_cat]
