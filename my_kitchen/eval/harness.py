"""Re-runnable eval harness for the recipe generator (Phase 4b, CP3).

Loops the golden briefs through the configured provider and reports, per brief,
a hard-constraint PASS/FAIL checklist plus the full recipes for eyeballing voice
quality. Saves a timestamped report so prompt iterations can be diffed.

DB-free: briefs are standalone dicts fed to build_user_prompt, so no seeding is
needed. The mock proves the plumbing for free (it's not constraint-aware, so it
WILL fail the allergen/preference asserts — that's expected); the real provider
proves the rules and the voice.
"""
import json
from datetime import datetime
from pathlib import Path

from ..llm.prompt import (
    SYSTEM_PROMPT, REFINE_SYSTEM_PROMPT, build_user_prompt, build_refine_prompt,
)
from ..llm.providers import get_provider, ProviderError
from ..llm.schema import extract_json, validate_and_normalize
from .golden_briefs import GOLDEN_BRIEFS, GOLDEN_REFINES

DEFAULT_EVAL_TEMPERATURE = 0.2  # low on purpose: tight, comparable diffs
OUTPUT_DIR = "eval_runs"


def _is_truncated(finish_reason):
    """True only when the model stopped because it hit the token ceiling.
    Handles Anthropic 'max_tokens', Gemini 'FinishReason.MAX_TOKENS', etc."""
    if finish_reason is None:
        return False
    s = str(finish_reason).lower()
    return "max_token" in s or "length" in s


def _recipe_text_blob(recipe):
    """All human-readable text of a normalised recipe, lowercased, for keyword checks."""
    parts = [recipe.get("title", ""), recipe.get("blurb", ""), recipe.get("intro", "")]
    for ing in recipe.get("ingredients", []):
        parts.append(str(ing.get("item", "")))
        parts.append(str(ing.get("unit", "")))
    for key in ("prep", "cook"):
        for step in recipe.get(key, []):
            parts.append(str(step.get("title", "")))
            parts.append(str(step.get("text", "")))
    for tip in recipe.get("tips", []):
        parts.append(str(tip.get("title", "")))
        parts.append(str(tip.get("text", "")))
    return " ".join(parts).lower()


def _optional_items(recipe):
    """Item names of a normalised recipe's optional lines (stored as to_buy)."""
    return [str(ing.get("item", "")) for ing in recipe.get("ingredients", []) if ing.get("to_buy")]


def _kitchen_names(brief):
    """Lowercased must-use, available and staple names — what's in the kitchen."""
    names = [i["name"] for i in (brief.get("must_use") or []) + (brief.get("available") or [])]
    return [n.lower() for n in names + list(brief.get("staples") or [])]


def _outside_kitchen(item, kitchen):
    """Crude: an item matching no kitchen name either way round is from outside."""
    low = item.lower()
    return not any(k in low or low in k for k in kitchen)


def _run_checks(parsed, normalized, finish_reason, assertions, expected=2, brief=None):
    """Return [(label, passed, detail), ...]. Labels ending '(info)' don't count
    toward the brief's overall pass."""
    checks = []
    max_optional = assertions.get("max_optional", 3)
    required = [k.lower() for k in assertions.get("required", [])]
    forbidden = [k.lower() for k in assertions.get("forbidden", [])]

    raw_count = len(parsed.get("recipes", [])) if isinstance(parsed, dict) else 0
    checks.append((f"exactly {'two recipes' if expected == 2 else 'one recipe'}",
                   raw_count == expected, f"got {raw_count}"))

    checks.append(("not truncated", not _is_truncated(finish_reason),
                   f"finish_reason={finish_reason}"))

    blobs = [_recipe_text_blob(r) for r in normalized]

    if required:
        missing = [f"'{kw}' missing from recipe {i + 1}"
                   for kw in required for i, blob in enumerate(blobs) if kw not in blob]
        checks.append(("must-use present in both", not missing, "; ".join(missing) or "ok"))

    if forbidden:
        hits = [f"'{kw}' found in recipe {i + 1}"
                for kw in forbidden for i, blob in enumerate(blobs) if kw in blob]
        checks.append(("no allergen present", not hits, "; ".join(hits) or "ok"))

    # 0.43.1: optional means "can be made without", in stock or not.
    optionals = [_optional_items(r) for r in normalized]
    over = [f"recipe {i + 1} has {len(o)}"
            for i, o in enumerate(optionals) if len(o) > max_optional]
    checks.append((f"<= {max_optional} optional per recipe", not over, "; ".join(over) or "ok"))

    if required:
        demoted = [f"'{item}' optional in recipe {i + 1}"
                   for i, o in enumerate(optionals) for item in o
                   if any(kw in item.lower() for kw in required)]
        checks.append(("must-use never optional", not demoted, "; ".join(demoted) or "ok"))

    # Over-tagging is the risk to eyeball: list every optional line, marking
    # the ones from outside the kitchen (the prompt allows at most two).
    kitchen = _kitchen_names(brief or {})
    listed = []
    for i, o in enumerate(optionals):
        marked = [f"{item} (outside)" if _outside_kitchen(item, kitchen) else item for item in o]
        listed.append(f"recipe {i + 1}: {', '.join(marked) or 'none'}")
    checks.append(("optional lines (info)", True, "; ".join(listed)))

    if expected == 2:
        titles = [r.get("title", "").strip().lower() for r in normalized]
        distinct = len(titles) == 2 and titles[0] != titles[1] and all(titles)
        checks.append(("two distinct titles", distinct,
                       " vs ".join(t or "(blank)" for t in titles)))

    if "servings" in assertions:
        got = [r.get("servings") for r in normalized]
        checks.append((f"servings == {assertions['servings']}",
                       all(g == assertions["servings"] for g in got), f"got {got}"))

    intros_ok = all(r.get("intro", "").strip() for r in normalized)
    checks.append(("intro present (info)", intros_ok,
                   "both" if intros_ok else "one or both blank"))

    return checks


def run_eval(config, provider_name=None, temperature=None, only=None, echo=print):
    """Run the golden briefs. `echo` is the output sink (click.echo from the CLI)."""
    cfg = dict(config)
    if provider_name:
        cfg["LLM_PROVIDER"] = provider_name
    cfg["LLM_TEMPERATURE"] = DEFAULT_EVAL_TEMPERATURE if temperature is None else temperature

    try:
        provider = get_provider(cfg)
    except ProviderError as e:
        echo(f"Could not build provider: {e}")
        return None

    briefs = GOLDEN_BRIEFS + GOLDEN_REFINES
    if only:
        briefs = [b for b in GOLDEN_BRIEFS + GOLDEN_REFINES if b["name"] == only]
        if not briefs:
            echo(f"No golden brief named '{only}'. "
                 f"Known: {', '.join(b['name'] for b in GOLDEN_BRIEFS + GOLDEN_REFINES)}")
            return None

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    lines = []

    def emit(text=""):
        echo(text)
        lines.append(text)

    emit(f"Recipe eval — provider={provider.name}:{provider.model} "
         f"temp={cfg['LLM_TEMPERATURE']}  {stamp}")
    emit("=" * 72)

    total_pass = 0
    for b in briefs:
        emit("")
        emit(f"### {b['name']}")
        if b.get("note"):
            emit(f"# what good looks like: {b['note']}")

        refine = "instruction" in b  # Phase 26: refine goldens
        expected = 1 if refine else 2
        if refine:
            system, user_prompt = REFINE_SYSTEM_PROMPT, build_refine_prompt(
                b["brief"], b["recipe"], b["instruction"],
                stick_to_stock=b.get("stick_to_stock", True), missing=b.get("missing"),
                household_recipe=b.get("household_recipe", False))
        else:
            system, user_prompt = SYSTEM_PROMPT, build_user_prompt(b["brief"])
        try:
            raw = provider.generate(system, user_prompt, brief=b["brief"])
        except ProviderError as e:
            emit(f"PROVIDER ERROR: {e}")
            continue
        finish_reason = getattr(provider, "last_finish_reason", None)

        try:
            parsed = extract_json(raw)
            normalized = validate_and_normalize(parsed, count=expected)
        except ValueError as e:
            emit(f"[FAIL] valid JSON to schema: {e}")
            emit("--- raw response ---")
            emit(raw or "(empty)")
            continue

        emit("[PASS] valid JSON to schema")
        brief_pass = True
        for label, passed, detail in _run_checks(parsed, normalized, finish_reason, b.get("assert", {}), expected,
                                           brief=b["brief"]):
            if label.endswith("(info)"):
                emit(f"[info] {label}: {detail}")
                continue
            if not passed:
                brief_pass = False
            emit(f"[{'PASS' if passed else 'FAIL'}] {label} — {detail}")

        if brief_pass:
            total_pass += 1

        emit("")
        emit("--- recipes ---")
        for i, r in enumerate(normalized, 1):
            emit(f"-- recipe {i} --")
            emit(json.dumps(r, indent=2, ensure_ascii=False))

    emit("")
    emit("=" * 72)
    emit(f"Hard-constraint pass: {total_pass}/{len(briefs)} briefs")

    Path(OUTPUT_DIR).mkdir(parents=True, exist_ok=True)
    out_path = Path(OUTPUT_DIR) / f"recipes_eval_{provider.name}_{stamp}.txt"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    echo(f"\nSaved report to {out_path}")
    return out_path
