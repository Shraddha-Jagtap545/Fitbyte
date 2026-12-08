"""Scoring logic for FitByte's "Recommended for you" list.

An opportunity is first checked against hard rules (same sport, not expired, age-eligible,
not already applied to). The ones that pass are given a 0-100 score from four weighted parts
and a list of plain-English reasons that the app can show to the athlete.
"""
from datetime import date, datetime

LEVELS = ["beginner", "intermediate", "advanced", "professional"]

# Weights add up to 100
WEIGHTS = {"level": 40, "city": 30, "timing": 20, "age": 10}


class ValidationError(ValueError):
    """Raised when the data sent to the recommender is missing or invalid."""


def _norm(text):
    return str(text or "").strip().lower()


def _level_index(value, who):
    level = _norm(value)
    if level not in LEVELS:
        raise ValidationError(f"{who}: level must be one of {LEVELS}, got {value!r}")
    return LEVELS.index(level)


def _parse_date(value, who):
    try:
        return datetime.strptime(str(value), "%Y-%m-%d").date()
    except ValueError:
        raise ValidationError(f"{who}: date must look like 2026-03-15, got {value!r}")


def _require(item, fields, who):
    if not isinstance(item, dict):
        raise ValidationError(f"{who} must be an object")
    missing = [f for f in fields if item.get(f) in (None, "")]
    if missing:
        raise ValidationError(f"{who}: missing {', '.join(missing)}")


def level_score(athlete_level, opp_level):
    """1.0 for the same level, then drops as the gap grows."""
    gap = abs(athlete_level - opp_level)
    return {0: 1.0, 1: 0.6, 2: 0.2}.get(gap, 0.0)


def city_score(athlete_city, opp_city):
    a, o = _norm(athlete_city), _norm(opp_city)
    if o in ("", "online", "any"):
        return 0.7, "Open to any location"
    if a and a == o:
        return 1.0, f"In your city ({str(opp_city).strip()})"
    return 0.3, f"In {str(opp_city).strip()}"


def timing_score(days_left):
    if days_left <= 14:
        return 1.0
    if days_left <= 30:
        return 0.8
    if days_left <= 90:
        return 0.5
    return 0.3


def score_opportunity(athlete, opp, today=None):
    """Return (score, reasons) or None if the opportunity is not suitable at all."""
    today = today or date.today()
    _require(athlete, ["sport", "level"], "athlete")
    _require(opp, ["id", "sport", "level", "date"], f"opportunity {opp.get('id', '?') if isinstance(opp, dict) else '?'}")
    who = f"opportunity {opp['id']}"

    # ---- hard rules ----
    if _norm(athlete["sport"]) != _norm(opp["sport"]):
        return None
    opp_date = _parse_date(opp["date"], who)
    days_left = (opp_date - today).days
    if days_left < 0:
        return None

    age = athlete.get("age")
    age_known = isinstance(age, (int, float)) and not isinstance(age, bool)
    if age_known:
        if opp.get("age_min") is not None and age < opp["age_min"]:
            return None
        if opp.get("age_max") is not None and age > opp["age_max"]:
            return None

    # ---- soft scoring ----
    a_level = _level_index(athlete["level"], "athlete")
    o_level = _level_index(opp["level"], who)
    lvl = level_score(a_level, o_level)
    city, city_reason = city_score(athlete.get("city"), opp.get("city"))
    timing = timing_score(days_left)
    has_age_rule = opp.get("age_min") is not None or opp.get("age_max") is not None
    age_part = 1.0 if (age_known and has_age_rule) else 0.5

    total = (WEIGHTS["level"] * lvl + WEIGHTS["city"] * city
             + WEIGHTS["timing"] * timing + WEIGHTS["age"] * age_part)

    reasons = ["Matches your sport (" + str(opp["sport"]).strip() + ")"]
    if lvl == 1.0:
        reasons.append(f"Right level ({_norm(opp['level'])})")
    elif lvl >= 0.6:
        reasons.append(f"Close to your level (looking for {_norm(opp['level'])})")
    else:
        reasons.append(f"Different level (looking for {_norm(opp['level'])})")
    reasons.append(city_reason)
    if days_left == 0:
        reasons.append("Happening today")
    elif days_left <= 14:
        reasons.append(f"Soon: in {days_left} days")
    elif days_left <= 60:
        reasons.append(f"In {days_left} days")
    else:
        reasons.append(f"In about {round(days_left / 30)} months")
    if age_known and has_age_rule:
        reasons.append("Fits your age group")

    return round(total, 1), reasons


def recommend(athlete, opportunities, applied_ids=None, limit=10, today=None):
    """Rank opportunities for one athlete. Returns a list of dicts, best first."""
    if not isinstance(opportunities, list):
        raise ValidationError("opportunities must be a list")
    applied = {str(i) for i in (applied_ids or [])}
    results = []
    for opp in opportunities:
        scored = score_opportunity(athlete, opp, today)
        if scored is None or str(opp["id"]) in applied:
            continue
        score, reasons = scored
        results.append({"id": opp["id"], "title": opp.get("title", ""), "score": score,
                        "reasons": reasons, "date": opp["date"]})
    results.sort(key=lambda r: (-r["score"], r["date"], str(r["id"])))
    return results[:limit]
