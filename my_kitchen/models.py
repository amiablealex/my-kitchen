import re
from datetime import datetime, timezone

from .extensions import db

from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

# The four fixed wizard lanes. Category *names* are freely configurable, but a
# category must map to one of these sections (spec section 3). Single source of
# truth, shared by the cook wizard (lane grouping) and the category manager.
SECTION_CHOICES = [
    ("protein", "Protein"),
    ("carb", "Carb"),
    ("veg", "Veg"),
    ("other", "Other"),
]
SECTION_KEYS = {key for key, _ in SECTION_CHOICES}

# Dietary tag types, in severity order — this list IS the display order in Manage
# and on the user edit page, so a new type slots in here and nowhere else.
#
# "preference" keeps its key (it's the column default and the value on every
# existing row) but changed meaning at 0.22.0: it is now a *diet style* — how
# someone eats generally — not a catch-all. Per-food dislikes moved to "avoid",
# because one type could never be worded correctly for both: "leave this out"
# is right for Pesto and nonsense for Vegetarian.
TAG_TYPE_CHOICES = [
    ("allergy", "Allergy — never use this"),
    ("avoid", "Dislike — leave it out"),
    ("preference", "Diet — how they eat generally"),
]

TAG_TYPE_KEYS = {key for key, _ in TAG_TYPE_CHOICES}

# Per-type UI copy. Kept next to TAG_TYPE_CHOICES so the labels, the help text
# and the prompt semantics can't drift apart, and so the wizard can reuse the
# same words the Manage page teaches. "group" is the plural heading; "help" is
# the one-line explanation of what the type actually does to a recipe.
TAG_TYPE_HINTS = {
    "allergy": {
        "group": "Allergies",
        "help": "Never used, in any form, and nothing made with it. Overrides "
                "everything else — including an ingredient you've deliberately chosen.",
        "examples": "Peanuts, shellfish, gluten",
    },
    "avoid": {
        "group": "Dislikes",
        "help": "A food someone simply doesn't like. Kept out of the whole recipe — "
                "ingredients, optional extras, even serving suggestions.",
        "examples": "Pesto, olives, coriander",
    },
    "preference": {
        "group": "Diets",
        "help": "How someone eats generally. Steers the whole recipe, but won't "
                "override an ingredient you've deliberately chosen.",
        "examples": "Vegetarian, gluten-free, nothing too spicy",
    },
}

# Meal types for the cook wizard (Phase 11). Hardcoded single source of truth —
# the DB-backed configurable version is deferred to the keystone phase. Each
# entry carries a `takes_cuisine` flag: cuisine-bearing types show the cuisine
# control and feed a cuisine line into the brief; non-cuisine types hide it and
# force cuisine to None (so a future "meal-type + cuisine" query stays clean).
# Lives here (not in wizard/routes.py) so llm/service.py can import the flag
# without a circular import — same pattern as SECTION_CHOICES above.
MEAL_TYPES = [
    ("Breakfast", True),
    ("Lunch", True),
    ("Dinner", True),
    ("Snack", True),
    ("Side dish", True),
    ("Dessert", False),
    ("Baking", False),
    ("Sauce or dressing", False),
]
MEAL_TYPE_NAMES = [name for name, _ in MEAL_TYPES]
DEFAULT_MEAL_TYPE = "Dinner"
_MEAL_TYPE_TAKES_CUISINE = {name: takes for name, takes in MEAL_TYPES}

# Cuisines (Phase 17). Kept here, not in wizard/routes.py, so llm/service.py can
# import the normaliser without a circular import (same reason as MEAL_TYPES).
# CUISINES are the real, taggable cuisines; the wizard additionally offers
# "Surprise me" — an open-choice request, NOT a tag.
CUISINES = [
    "British", "Italian", "French", "Mediterranean",
    "Middle Eastern & North African", "Indian", "Asian", "Mexican",
]
SURPRISE_ME = "Surprise me"
WIZARD_CUISINES = CUISINES + [SURPRISE_ME]

# Max length of a recipe note (Phase 19). Lives here, not in wizard/routes.py,
# so the route and the template's maxlength hint share one source of truth —
# same pattern as MEAL_TYPES. Server-side check is authoritative; the HTML
# attribute is only a courtesy to the browser.
COMMENT_MAX_CHARS = 2000

# Special request (Phase 25): the free-text steer typed on the wizard's review
# step. Short on purpose — it's a nudge on the dish, not a second brief — and
# capped server-side; the textarea's maxlength is a courtesy.
SPECIAL_REQUEST_MAX_CHARS = 280

# @kitchen questions (Phase 27): the prefix that turns a note into a question,
# and a cap on question length (shorter than a note — it's a question).
KITCHEN_MENTION = "@kitchen"
QUESTION_MAX_CHARS = 500

# "Where it's from" on a user or imported recipe (0.37.0): free text such as
# "Mum's cookbook", shown under the title. Shared by the route and the form.
SOURCE_NOTE_MAX_CHARS = 80


def recipe_cuisine_from(value):
    """Map a generation's requested cuisine to a recipe cuisine TAG. 'Surprise me'
    and None/'' aren't real cuisines -> None; a concrete one is kept (validated
    against CUISINES so a stray value can't become a bogus tag)."""
    if not value or value == SURPRISE_ME:
        return None
    return value if value in CUISINES else None


def meal_type_takes_cuisine(name):
    """True if the meal type carries a cuisine. Unknown names default to True
    (never accidentally suppress cuisine for an unrecognised value — callers
    validate the name against MEAL_TYPE_NAMES separately)."""
    return _MEAL_TYPE_TAKES_CUISINE.get(name, True)

def utcnow():
    """Timezone-aware UTC now; works on 3.11 and avoids the 3.12 utcnow() deprecation."""
    return datetime.now(timezone.utc)


# --- association table for users <-> dietary tags (Phase 1; empty in the MVP) ---
user_dietary_tags = db.Table(
    "user_dietary_tags",
    db.Column("user_id", db.Integer, db.ForeignKey("users.id"), primary_key=True),
    db.Column("tag_id", db.Integer, db.ForeignKey("dietary_tags.id"), primary_key=True),
)

# --- association table for users <-> favourited recipes ---
# Favourites are per-user: recipes are shared objects (two per generation, either
# viewable by anyone), so a flag on the recipe can't say *who* favourited it.
# This join is the relationship — mirrors user_dietary_tags.
recipe_favourites = db.Table(
    "recipe_favourites",
    db.Column("user_id", db.Integer, db.ForeignKey("users.id"), primary_key=True),
    db.Column("recipe_id", db.Integer, db.ForeignKey("recipes.id"), primary_key=True),
)


# A person's colour (0.29.3): one of a small fixed set drawn from the app's
# palette, shown wherever the app marks who someone is (recipe rows, notes,
# Household). Stored as the key; NULL means "not chosen", which falls back to
# the old id-based rotation so nobody's colour changes on upgrade.
USER_COLOURS = [
    ("teal", "Teal"), ("lime", "Lime"), ("sun", "Sun"), ("orange", "Orange"),
    ("pink", "Pink"), ("lilac", "Lilac"), ("sky", "Sky"),
]
USER_COLOUR_KEYS = {k for k, _ in USER_COLOURS}
_FALLBACK_COLOURS = ["teal", "pink", "orange", "lime"]   # the pre-0.29.3 rotation


class User(db.Model, UserMixin):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String, unique=True, nullable=False)
    password_hash = db.Column(db.String, nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    colour = db.Column(db.String(16), nullable=True)

    @property
    def colour_key(self):
        if self.colour in USER_COLOUR_KEYS:
            return self.colour
        return _FALLBACK_COLOURS[((self.id or 1) - 1) % len(_FALLBACK_COLOURS)]

    dietary_tags = db.relationship(
        "DietaryTag", secondary=user_dietary_tags, backref="users"
    )

    # Per-user favourites. backref gives Recipe.favourited_by (the users who
    # favourited that recipe), used to render the star state per logged-in user.
    favourite_recipes = db.relationship(
        "Recipe", secondary=recipe_favourites, backref="favourited_by"
    )

    # UserMixin supplies is_authenticated / is_anonymous / get_id(). Our own
    # is_active *column* shadows UserMixin's always-True version — exactly what
    # we want: Flask-Login's login_user() refuses a user whose is_active is
    # False, so a retired user can't log in.
    def set_password(self, raw_password):
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        if not self.password_hash:
            return False
        return check_password_hash(self.password_hash, raw_password)


class DietaryTag(db.Model):
    __tablename__ = "dietary_tags"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String, unique=True, nullable=False)
    # type: "allergy" | "avoid" | "preference"  (string for create_all flexibility)
    type = db.Column(db.String, nullable=False, default="preference")


class Category(db.Model):
    __tablename__ = "categories"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String, unique=True, nullable=False)
    # section: "protein" | "carb" | "veg" | "other"  (the four fixed wizard lanes)
    section = db.Column(db.String, nullable=False)
    display_order = db.Column(db.Integer, default=0, nullable=False)

    ingredients = db.relationship("Ingredient", backref="category")

    @staticmethod
    def ordering():
        """ORDER BY for categories everywhere (0.30.0): section first, in the
        fixed lane order, then the household's order WITHIN the section, then
        name. display_order is a position inside its section (1, 2, 3 …), so
        a new carb category sits with the other carbs, not at the bottom."""
        rank = db.case({k: i for i, (k, _) in enumerate(SECTION_CHOICES)},
                       value=Category.section, else_=len(SECTION_CHOICES))
        return (rank, Category.display_order, db.func.lower(Category.name))


class Ingredient(db.Model):
    __tablename__ = "ingredients"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String, unique=True, nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False)
    is_staple = db.Column(db.Boolean, default=False, nullable=False)
    in_stock = db.Column(db.Boolean, default=False, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    note = db.Column(db.String, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)
    # "A kind of" (0.39.0): Fusilli.parent -> Pasta. One level only (an
    # ingredient with kinds can't be a kind — the routes enforce it). A line
    # linked to the general one is satisfied by any kind in stock; a line
    # linked to a kind still needs that kind.
    parent_id = db.Column(db.Integer, db.ForeignKey("ingredients.id"), nullable=True)
    kinds = db.relationship("Ingredient", backref=db.backref("parent", remote_side=[id]),
                            order_by="Ingredient.name")

    @property
    def on_hand(self):
        """In the kitchen itself: a staple (assumed in), or in stock and not
        retired."""
        return self.is_staple or (self.in_stock and self.is_active)

    def available_as(self):
        """What makes this ingredient available for a recipe line linked to
        it, or None: itself, or (0.39.0) the first of its kinds on hand. A
        retired general one still counts its kinds — they're real stock."""
        if self.on_hand:
            return self
        return next((k for k in self.kinds if k.on_hand), None)


class Equipment(db.Model):
    __tablename__ = "equipment"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String, nullable=False)
    is_available = db.Column(db.Boolean, default=True, nullable=False)


class Generation(db.Model):
    __tablename__ = "generations"
    id = db.Column(db.Integer, primary_key=True)
    created_by_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    cuisine = db.Column(db.String, nullable=True)
    # meal_type: e.g. "Dinner" (default) or "Dessert". Nullable parallel to
    # cuisine (Phase 11). recipes.meal_type belongs to the later keystone
    # migration — NOT here.
    meal_type = db.Column(db.String, nullable=True)
    # time_band: "quick" | "relaxed"
    time_band = db.Column(db.String, nullable=True)
    servings = db.Column(db.Integer, nullable=True)
    cooking_for_user_ids = db.Column(db.JSON, nullable=True)
    guest_count = db.Column(db.Integer, default=0, nullable=False)
    selected_ingredient_ids = db.Column(db.JSON, nullable=True)
    creative_seed = db.Column(db.String, nullable=True)
    model = db.Column(db.String, nullable=True)
    raw_prompt = db.Column(db.Text, nullable=True)
    error = db.Column(db.Text, nullable=True)
    # status: "running" | "done" | "error" (Phase 12, async generation). The
    # Generation row IS the job — no separate jobs table. NULL means a legacy,
    # pre-Phase-12 row: it predates async and is already complete, so every
    # status branch MUST treat NULL as "done" (historical rows still render in
    # history/choice). Set "running" by the synchronous starter, then "done" or
    # "error" by the background thread (or by the poll's stale guard).
    status = db.Column(db.String, nullable=True)
    # archived_at (Phase 24): used ONLY for failed generations, which have no
    # recipes to archive. A generation with recipes is archived through its
    # recipes (recipes.archived_at is the truth for anything with content).
    archived_at = db.Column(db.DateTime, nullable=True)
    # special_request (Phase 25): the cook's free-text steer for this run,
    # already cleaned + capped. NULL = none given.
    special_request = db.Column(db.Text, nullable=True)
    # Token usage (Phase 25), summed across the retry-once attempts. output
    # includes thinking tokens (billed as output). NULL = not tracked (pre-0.25
    # rows, or the provider reported nothing). Cost is never stored — the usage
    # page prices tokens at render time from MODEL_PRICES.
    input_tokens = db.Column(db.Integer, nullable=True)
    output_tokens = db.Column(db.Integer, nullable=True)
    # --- Regenerate + refine (Phase 26) ---
    # kind: NULL/"generate" (the wizard), "regenerate" (Neither — try again,
    # from parent_generation_id's brief) or "refine" (one revised version of
    # source_recipe_id, per `instruction`). A refine's single recipe becomes its
    # family's main version in the same commit (0.41.0: versions.reseat_main —
    # every other version's was_chosen goes False, not just the source's).
    kind = db.Column(db.String, nullable=True)
    parent_generation_id = db.Column(db.Integer, db.ForeignKey("generations.id"), nullable=True)
    source_recipe_id = db.Column(db.Integer, db.ForeignKey("recipes.id"), nullable=True)
    instruction = db.Column(db.Text, nullable=True)

    # foreign_keys is required on both since Phase 26 added a second FK path
    # between generations and recipes (source_recipe_id).
    recipes = db.relationship("Recipe", backref="generation",
                              foreign_keys="Recipe.generation_id")
    source_recipe = db.relationship("Recipe", foreign_keys=[source_recipe_id])
    # Read-only link to the cook. The created_by_user_id FK column already
    # exists, so this is ORM-level only — no migration, and autogenerate won't
    # report a schema diff from it.
    created_by = db.relationship("User")

class Recipe(db.Model):
    __tablename__ = "recipes"
    id = db.Column(db.Integer, primary_key=True)
    # generation_id is NULLABLE from the keystone (Phase 3b): AI recipes carry one,
    # but user-created and imported recipes (later phases) have no generation.
    generation_id = db.Column(db.Integer, db.ForeignKey("generations.id"), nullable=True)
    title = db.Column(db.String, nullable=False)
    blurb = db.Column(db.String, nullable=True)
    # intro: energetic context paragraph (the why / culinary framing). Phase 4b.
    intro = db.Column(db.Text, nullable=True)
    servings = db.Column(db.Integer, nullable=True)
    # ingredients_json: [{item, amount, unit, to_buy}] (to_buy = optional, see
    # RecipeIngredient.to_buy). Stays the DISPLAY source
    # in 3b — the new recipe_ingredients rows are the structured/queryable mirror,
    # not yet shown on the recipe page (that's the user-created-recipes phase).
    ingredients_json = db.Column(db.JSON, nullable=True)
    # prep_steps_json / cook_steps_json: [{title, text, timer_minutes}]
    prep_steps_json = db.Column(db.JSON, nullable=True)
    cook_steps_json = db.Column(db.JSON, nullable=True)
    # tips_json: optional [{title, text}] — finishing touches / serving / troubleshooting. Phase 4b.
    tips_json = db.Column(db.JSON, nullable=True)
    was_chosen = db.Column(db.Boolean, default=False, nullable=False)
    raw_response = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    # --- Keystone meta (Phase 3b) ---
    # source: provenance — "ai" | "user" | "imported". NOT NULL; every recipe is
    # "ai" this phase and the write path sets it explicitly. Added via the
    # temp-server_default-then-drop Alembic pattern so the migration is safe on a
    # populated table; the steady-state column carries no DB default, keeping the
    # write path authoritative (an unset source fails loudly — desirable).
    source = db.Column(db.String, nullable=False)
    # meal_type: copied FORWARD from the generation at write time so post-3b
    # recipes are suggestion-ready. Nullable (legacy generations; user/imported
    # provenance later). recipes.meal_type is owned here, not on generations.
    meal_type = db.Column(db.String, nullable=True)
    # cuisine: the recipe's cuisine TAG (Phase 17). Nullable — not every recipe has
    # one (non-cuisine meal types, "Surprise me" generations, or simply untagged).
    # For AI recipes, copied forward from the generation at write time. Editable on
    # the recipe page + the create/edit form; gated by meal type (only cuisine-
    # bearing meal types keep it).
    cuisine = db.Column(db.String, nullable=True)
    # time_band: the recipe's "quick" | "relaxed" tag (Phase 18). DISPLAY ONLY —
    # it drives the suggestion card's time badge and is NEVER part of the
    # suggestions match query. Nullable: AI recipes copy it forward from the
    # generation; user recipes set it on the create/edit form ("no time" = NULL);
    # legacy / imported rows may have none.
    time_band = db.Column(db.String, nullable=True)
    # created_by_user_id: the recipe's author. For AI recipes = the generation's
    # cook. Nullable FK (user/imported provenance comes later).
    created_by_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    # Archive (Phase 24): a soft delete, household-wide (shared and attributed,
    # like notes). NULL = live. An archived recipe drops out of History,
    # Favourites and wizard suggestions — filter with Recipe.live() — but its
    # own URL still renders, with a restore banner. Never hard-deleted.
    archived_at = db.Column(db.DateTime, nullable=True)
    archived_by_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    # Where an imported recipe came from (Phase 34): shown as "from
    # bbcgoodfood.com" on the recipe page and its print view. NULL otherwise,
    # except that an AI version of such a recipe carries it forward (0.42.0).
    source_url = db.Column(db.String, nullable=True)
    # How an imported recipe came in (Phase 35): "link" | "text" | "photo".
    # A photo import has no URL, so this is what lets the page say "from a
    # photo". NULL for AI and hand-made recipes (and 0.34 imports).
    import_method = db.Column(db.String, nullable=True)
    # Where it's from, in the household's words (0.37.0): "Mum's cookbook".
    # User and imported recipes (set on the create/edit form), and carried to
    # their AI versions (0.42.0). Shown in place of the web host when both
    # exist — source_url itself stays fixed.
    source_note = db.Column(db.String, nullable=True)

    @property
    def source_host(self):
        """'https://www.bbcgoodfood.com/recipes/x' -> 'bbcgoodfood.com'."""
        if not self.source_url:
            return None
        from urllib.parse import urlparse
        host = urlparse(self.source_url).netloc.lower()
        return host[4:] if host.startswith("www.") else host or None

    @property
    def provenance(self):
        """(label, url) for the meta line under the title and the print view,
        or None (0.37.0). One place decides the order: AI recipes say so; then
        the household's own note; then the web host; then "from a photo". A
        note on a web import replaces the host as the link text, same link.
        Pasted-text and hand-made recipes with no note show nothing."""
        if self.source == "ai":
            # 0.42.0: a version of an imported or noted recipe carries the
            # original's link and note forward, so the credit isn't lost.
            origin = self.source_note or self.source_host
            if origin:
                return (f"AI version of a recipe from {origin}", self.source_url)
            return ("AI generated", None)
        if self.source_note:
            return (f"from {self.source_note}", self.source_url)
        if self.source_host:
            return (f"from {self.source_host}", self.source_url)
        if self.import_method == "photo":
            return ("from a photo", None)
        return None

    # Structured, catalogue-linked ingredient lines (Phase 3b). order_by position
    # so the collection mirrors the recipe's ingredient order; delete-orphan so a
    # deleted recipe takes its lines with it (recipe_id is NOT NULL — no orphans).
    ingredients = db.relationship(
        "RecipeIngredient",
        backref="recipe",
        order_by="RecipeIngredient.position",
        cascade="all, delete-orphan",
    )
    # Household notes on this recipe (Phase 19). order_by created_at gives the
    # oldest-first chronology for free, so no template or route can get the
    # order wrong. delete-orphan: a deleted recipe takes its notes with it
    # (recipe_id is NOT NULL — no orphans), mirroring `ingredients` above.
    comments = db.relationship(
        "RecipeComment",
        backref="recipe",
        order_by="RecipeComment.created_at",
        cascade="all, delete-orphan",
    )
    # Read-only link to the author. The created_by_user_id FK column carries the
    # value; this is ORM-level only, so it reports no schema diff. foreign_keys
    # is required since Phase 24 added a second FK to users (archived_by).
    author = db.relationship("User", foreign_keys=[created_by_user_id])
    archived_by = db.relationship("User", foreign_keys=[archived_by_user_id])

    @property
    def refined_from(self):
        """The version this recipe was refined from, or None (Phase 26)."""
        g = self.generation
        if g is not None and g.kind == "refine":
            return g.source_recipe
        return None

    @property
    def suggestable(self):
        """Can come up in suggestions and the home page's "could make" line:
        anything hand-written or imported, and AI recipes that were chosen. An
        unchosen AI recipe never does, so its unlinked lines don't matter
        (0.38.0: the unlinked note and filter skip it). 0.41.0: any version of
        a recipe that has versions can come up too (suggestions pick one per
        family), so a refine output, or a recipe that was refined, counts."""
        if self.source != "ai" or self.was_chosen:
            return True
        if self.generation is not None and self.generation.kind == "refine":
            return True
        return (Generation.query
                .filter(Generation.kind == "refine", Generation.source_recipe_id == self.id,
                        Generation.status == "done")
                .first() is not None)

    @property
    def is_archived(self):
        return self.archived_at is not None

    @classmethod
    def live(cls):
        """Filter clause for non-archived recipes. Every list surface (History,
        Favourites, suggestions) goes through this so none can forget it."""
        return cls.archived_at.is_(None)


class RecipeIngredient(db.Model):
    """One ingredient line of a recipe, linked (when resolved) to the catalogue.

    Keystone Phase 3b — the migration that makes ingredients a first-class,
    joinable table. ``raw_text`` preserves the AI's original ingredient string for
    display; ``ingredient_id`` is the resolver's catalogue link, NULL when
    unmatched (off-catalogue, or a genuine catalogue gap — both degrade
    gracefully). ``amount``/``unit``/``to_buy``/``position`` are copied verbatim
    from the AI output. ``amount`` is stored as text on purpose: the model emits
    it untouched (``"a splash"``, ``"½"``, ``2``), so a numeric column would lose
    or reject those — ``raw_text`` plus a string amount/unit preserve display
    fidelity. This table is the authoritative structured source the user-created
    recipes phase makes editable, and the suggestions query later joins on
    ``ingredient_id``.
    """
    __tablename__ = "recipe_ingredients"
    id = db.Column(db.Integer, primary_key=True)
    recipe_id = db.Column(db.Integer, db.ForeignKey("recipes.id"), nullable=False)
    ingredient_id = db.Column(db.Integer, db.ForeignKey("ingredients.id"), nullable=True)
    raw_text = db.Column(db.String, nullable=False)
    amount = db.Column(db.String, nullable=True)
    unit = db.Column(db.String, nullable=True)
    # "Optional": the dish can be made without this line. Despite the name it
    # does NOT mean "not in stock" (0.43.1): the AI marks a garnish optional
    # whether or not it's in, and the recipe form's "optional extra" box sets
    # it for hand-made recipes. Suggestions, the stock marks and the unlinked
    # note all skip optional lines. Name kept to avoid a column rename.
    to_buy = db.Column(db.Boolean, default=False, nullable=False)
    position = db.Column(db.Integer, nullable=False)

    # The "or" alternative (0.38.0): "1 cup cauliflower or broccoli" can link
    # both, and either in stock satisfies the line. Deliberately one at most,
    # and only offered where the line's own wording says "or" (offers_or) —
    # it's for recipes that name a choice, not a substitution system. Only set
    # when ingredient_id is set (unlinking the main link promotes this one).
    alt_ingredient_id = db.Column(db.Integer, db.ForeignKey("ingredients.id"), nullable=True)

    # Read-only links to the catalogue ingredients (None when unmatched).
    ingredient = db.relationship("Ingredient", foreign_keys=[ingredient_id])
    alt_ingredient = db.relationship("Ingredient", foreign_keys=[alt_ingredient_id])

    _OR_WORD = re.compile(r"\bor\b", re.IGNORECASE)

    @property
    def offers_or(self):
        """True when the line's own text names a choice ("… or …") — the only
        lines an alternative link may be added to (0.38.0)."""
        return bool(self._OR_WORD.search(self.raw_text or ""))

    def satisfied_by(self):
        """The ingredient that lets this line be cooked from what's in, or
        None: its link (or, 0.39.0, one of the link's kinds), then the "or"
        alternative likewise. The one rule shared by the stock marks and
        wizard/suggestions._is_cookable."""
        for ing in (self.ingredient, self.alt_ingredient):
            hit = ing.available_as() if ing is not None else None
            if hit is not None:
                return hit
        return None

    @property
    def satisfied(self):
        return self.satisfied_by() is not None

    @property
    def stock_label(self):
        """The mark's title: "In stock", or "In stock (Fusilli)" when it's
        another ingredient — a kind, or the "or" alternative — that covers it."""
        hit = self.satisfied_by()
        if hit is None or hit is self.ingredient:
            return "In stock"
        return f"In stock ({hit.name})"

    @property
    def stock_state(self):
        """The recipe page's stock mark for this line (0.37.0): "have" (tick),
        "need" (pink dot), "unlinked" (dash) or "none" (an optional extra that
        isn't in — never alarming, as it never blocks cooking). Uses the same
        rule as suggestions, so the marks and suggestions agree."""
        if self.ingredient is None:
            return "unlinked"
        if self.satisfied:
            return "have"
        return "none" if self.to_buy else "need"


class RecipeComment(db.Model):
    """One household note on a recipe (Phase 19).

    Free-text cooking log — "cooked 5/6, needed longer in the oven" — attributed
    to the member who wrote it and timestamped. Many per user per recipe: a
    second cook gets a second note rather than overwriting the first, so the
    history of a recipe reads chronologically.

    A real entity, not a join table. The roadmap's "per-person values are join
    tables" rule covers *one value per (user, thing)* — favourites, dietary
    tags. A note is many-per-pair with its own content and timestamp, so it
    needs its own PK.

    Notes are SHARED and attributed (like ingredient links), not per-user (like
    favourites). Deliberately NOT wired into the generation brief or the
    suggestions query — feeding the household's own verdicts back to the model
    is the same leading-the-witness trap the roadmap recorded for ratings.

    No updated_at: notes aren't editable. A timestamp on editable text is a
    small lie, and the correction mechanism is a second note.
    """
    __tablename__ = "recipe_comments"
    id = db.Column(db.Integer, primary_key=True)
    recipe_id = db.Column(db.Integer, db.ForeignKey("recipes.id"), nullable=False)
    # Nullable to match recipes.created_by_user_id / generations.created_by_user_id
    # — display guards for None with the same "unknown" fallback.
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    # --- @kitchen questions (Phase 27) ---
    # kind: NULL/"note" (a household note) or "question" (posted with an
    # @kitchen prefix; `body` holds the question without it). The AI's answer
    # lives on the SAME row, so the reply needs no threading column and goes
    # when the question is deleted. answer_status: "pending" | "done" |
    # "error". model + tokens make each question a countable, priceable call
    # on the usage page, exactly like a Generation row.
    kind = db.Column(db.String, nullable=True)
    answer = db.Column(db.Text, nullable=True)
    answer_status = db.Column(db.String, nullable=True)
    answered_at = db.Column(db.DateTime, nullable=True)
    # Phase 29: when the answer proposes a change big enough to warrant a new
    # version (not a like-for-like swap), the model's one-line instruction for
    # it. Drives "Make this version N" under the reply; NULL means no button.
    suggested_change = db.Column(db.Text, nullable=True)
    model = db.Column(db.String, nullable=True)
    input_tokens = db.Column(db.Integer, nullable=True)
    output_tokens = db.Column(db.Integer, nullable=True)

    # Read-only link to the note's author (None if the user was removed).
    author = db.relationship("User")

    @property
    def is_question(self):
        return self.kind == "question"


class AiCall(db.Model):
    """One AI call that isn't a generation or an @kitchen question (Phase 33):
    reading a receipt, matching pasted list lines, and later imports.

    Same reason as the other two: every call is a row, so a daily limit is a
    COUNT and the usage page can price it from the stored tokens. Nothing the
    call read is stored — no image, no text, no reply — only who, what kind,
    which model, the tokens and whether it worked.
    """
    __tablename__ = "ai_calls"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    kind = db.Column(db.String, nullable=False)          # "receipt" | "match"
    model = db.Column(db.String, nullable=True)          # "provider:model"
    input_tokens = db.Column(db.Integer, nullable=True)
    output_tokens = db.Column(db.Integer, nullable=True)
    status = db.Column(db.String, nullable=False, default="done")  # "done" | "error"
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    created_by = db.relationship("User")


class StockEvent(db.Model):
    """One change to an ingredient's stock, kept so the app can tell what
    you usually have in and what's just run out (0.43.0, "Worth picking up").

    Stock itself stays a yes/no on the ingredient; this is only its history,
    recorded from 0.43.0 on (nothing earlier can be recovered). Kinds:
      in / out    a non-staple marked in or out of stock
      used        a staple's last bit used up (the staple stays a staple)
      cleared     that flag cleared: bought, or "Got it"
      dismissed   "Not this time" on the suggestions page
    Written only through stock.history.record, which folds a quick Undo back
    into nothing instead of logging both halves.
    """
    __tablename__ = "stock_events"
    id = db.Column(db.Integer, primary_key=True)
    ingredient_id = db.Column(db.Integer, db.ForeignKey("ingredients.id"), nullable=False)
    kind = db.Column(db.String, nullable=False)
    # Where it came from: stock, list, receipt, recipe, shopping, undo.
    source = db.Column(db.String, nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    __table_args__ = (db.Index("ix_stock_events_ingredient_created", "ingredient_id", "created_at"),)
