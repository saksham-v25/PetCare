from __future__ import annotations

from collections import Counter
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple


def _clean_text(value: Any) -> str:
    return str(value or "").strip().lower()


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return default


def _contains_any(text: str, terms: Iterable[str]) -> bool:
    return any(term in text for term in terms)


def _normalize_size(value: Optional[str]) -> Optional[str]:
    text = _clean_text(value)
    if not text:
        return None
    if text in {"xlarge", "extra large", "extra-large"}:
        return "xlarge"
    if text.startswith("small"):
        return "small"
    if text.startswith("medium"):
        return "medium"
    if text.startswith("large"):
        return "large"
    return text


def _normalize_species(value: Optional[str]) -> Optional[str]:
    text = _clean_text(value)
    if not text:
        return None
    if "dog" in text:
        return "dog"
    if "cat" in text:
        return "cat"
    return "other"


def _normalize_home(value: Optional[str]) -> Optional[str]:
    text = _clean_text(value)
    if not text:
        return None
    if "apart" in text:
        return "apartment"
    if "house" in text:
        return "house"
    if "farm" in text:
        return "farm"
    return text


def _normalize_experience(value: Optional[str]) -> Optional[str]:
    text = _clean_text(value)
    if not text:
        return None
    if "first" in text:
        return "first-time"
    if "intermediate" in text:
        return "intermediate"
    if "experienced" in text:
        return "experienced"
    return text


def _normalize_activity(value: Optional[str]) -> Optional[str]:
    text = _clean_text(value)
    if not text:
        return None
    if "calm" in text or "quiet" in text or "low" in text:
        return "calm"
    if "active" in text or "high" in text:
        return "active"
    return "moderate"


def _normalize_budget(value: Optional[str]) -> Optional[str]:
    text = _clean_text(value)
    if not text:
        return None
    if "low" in text or "budget" in text:
        return "low"
    if "high" in text or "premium" in text:
        return "high"
    return "medium"


def _normalize_grooming(value: Optional[str]) -> Optional[str]:
    text = _clean_text(value)
    if not text:
        return None
    if "low" in text:
        return "low"
    if "high" in text:
        return "high"
    return "medium"


def _normalize_age_band(value: Optional[str]) -> Optional[str]:
    text = _clean_text(value)
    if not text:
        return None
    if "kitten" in text or "puppy" in text or "young" in text:
        return "young"
    if "adult" in text or "grown" in text:
        return "adult"
    if "senior" in text or "older" in text:
        return "senior"
    return text


def _normalize_time(value: Optional[str], away_hours_per_day: Optional[int]) -> Optional[str]:
    text = _clean_text(value)
    if text:
        if "<" in text or "less than 1" in text:
            return "low"
        if "1-3" in text or "1 to 3" in text:
            return "medium"
        if "> 3" in text or "more than 3" in text or "3+" in text:
            return "high"
    if away_hours_per_day is None:
        return None
    if away_hours_per_day <= 1:
        return "low"
    if away_hours_per_day <= 4:
        return "medium"
    return "high"


def normalize_quiz_profile(request: Any) -> Dict[str, Any]:
    return {
        "preferred_breed": _clean_text(getattr(request, "preferred_breed", None)),
        "preferred_age": _normalize_age_band(getattr(request, "preferred_age", None)),
        "home_type": _normalize_home(getattr(request, "home_type", None)),
        "activity_level": _normalize_activity(getattr(request, "activity_level", None)),
        "experience_level": _normalize_experience(getattr(request, "experience_level", None)),
        "has_kids": getattr(request, "has_kids", None),
        "has_other_pets": getattr(request, "has_other_pets", None),
        "away_hours_per_day": getattr(request, "away_hours_per_day", None),
        "location": _clean_text(getattr(request, "location", None)),
        "notes": _clean_text(getattr(request, "notes", None)),
        "budget_range": _normalize_budget(getattr(request, "budget_range", None)),
        "preferred_size": _normalize_size(getattr(request, "preferred_size", None)),
        "preferred_species": _normalize_species(getattr(request, "preferred_species", None)),
        "grooming_tolerance": _normalize_grooming(getattr(request, "grooming_tolerance", None)),
        "time_available_daily": _normalize_time(getattr(request, "time_available_daily", None), getattr(request, "away_hours_per_day", None)),
        "allergy_sensitivity": getattr(request, "allergy_sensitivity", None),
    }


def _pet_traits(pet: Dict[str, Any]) -> Dict[str, Any]:
    text = " ".join(
        [
            _clean_text(pet.get("name")),
            _clean_text(pet.get("species")),
            _clean_text(pet.get("breed")),
            _clean_text(pet.get("description")),
            " ".join([_clean_text(tag) for tag in pet.get("temperament_tags", [])]),
            _clean_text(pet.get("health_notes")),
            _clean_text(pet.get("location")),
        ]
    )
    size = _normalize_size(pet.get("size"))
    species = _normalize_species(pet.get("species")) or "other"
    age = _safe_int(pet.get("age"), 0)
    age_band = "young" if age <= 1 else "adult" if age <= 7 else "senior"
    return {
        "text": text,
        "size": size,
        "species": species,
        "age": age,
        "age_band": age_band,
        "temperament_tags": [str(tag).strip().lower() for tag in pet.get("temperament_tags", []) if str(tag).strip()],
    }


def _favorite_profile(favorite_pets: Sequence[Dict[str, Any]], adoption_history: Sequence[Dict[str, Any]]) -> Dict[str, Counter]:
    species = Counter()
    size = Counter()
    breeds = Counter()
    for pet in list(favorite_pets) + list(adoption_history):
        if pet.get("species"):
            species[_normalize_species(pet.get("species")) or "other"] += 1
        if pet.get("size"):
            size[_normalize_size(pet.get("size")) or "unknown"] += 1
        if pet.get("breed"):
            breeds[_clean_text(pet.get("breed"))] += 1
    return {"species": species, "size": size, "breed": breeds}


def _pick_top(counter: Counter) -> Optional[str]:
    if not counter:
        return None
    return counter.most_common(1)[0][0]


def _score_component(label: str, weight: int, value: float, reason: Optional[str] = None, caution: Optional[str] = None) -> Dict[str, Any]:
    value = max(0.0, min(1.0, value))
    return {
        "label": label,
        "weight": weight,
        "value": value,
        "reason": reason,
        "caution": caution,
    }


def _breed_match_score(preferred_breed: Optional[str], pet_text: str) -> Tuple[float, Optional[str]]:
    if not preferred_breed:
        return 0.5, None
    if preferred_breed in pet_text:
        return 1.0, f"Matches your preferred breed: {preferred_breed.title()}"
    # softer breed-family matching for practical recommendations
    breed_tokens = [token for token in preferred_breed.split() if len(token) > 2]
    if breed_tokens and any(token in pet_text for token in breed_tokens):
        return 0.8, f"Close to your preferred breed: {preferred_breed.title()}"
    return 0.15, f"Does not closely match preferred breed: {preferred_breed.title()}"


def _age_match_score(preferred_age: Optional[str], pet_age: int) -> Tuple[float, Optional[str], Optional[str]]:
    if not preferred_age:
        return 0.5, None, None
    if pet_age <= 1:
        pet_band = "young"
    elif pet_age <= 7:
        pet_band = "adult"
    else:
        pet_band = "senior"

    mapping = {
        "young": {"young": 1.0, "adult": 0.75, "senior": 0.35},
        "adult": {"young": 0.7, "adult": 1.0, "senior": 0.55},
        "senior": {"young": 0.25, "adult": 0.55, "senior": 1.0},
    }
    score = mapping.get(preferred_age, {}).get(pet_band, 0.55)
    reason = f"Fits your preferred age group: {preferred_age}"
    caution = None if score >= 0.75 else "Age is a partial match, so energy level may matter more than age."
    return score, reason, caution


def _home_score(home_type: Optional[str], pet: Dict[str, Any], traits: Dict[str, Any]) -> Tuple[float, List[str], List[str]]:
    reasons: List[str] = []
    cautions: List[str] = []
    size = traits["size"]
    temperament = traits["text"]
    if not home_type:
        return 0.55, reasons, cautions
    if home_type == "apartment":
        score = 0.5
        if size in {"small", "medium"}:
            score += 0.25
            reasons.append("Well suited to apartment living based on size")
        if _contains_any(temperament, ["calm", "quiet", "gentle", "low energy", "easygoing", "indoor", "apartment friendly"]):
            score += 0.2
            reasons.append("Has a calm or indoor-friendly temperament")
        if size == "large" or _contains_any(temperament, ["high energy", "very active", "needs yard"]):
            score -= 0.25
            cautions.append("May need more space or more exercise than an apartment typically offers")
        return max(0.0, min(1.0, score)), reasons, cautions
    if home_type == "house":
        score = 0.55
        if size in {"medium", "large", "xlarge"}:
            score += 0.2
            reasons.append("House setting gives room for a larger pet")
        if _contains_any(temperament, ["playful", "active", "energetic", "needs exercise", "outdoor"]):
            score += 0.15
            reasons.append("Can better support an active lifestyle in a house")
        return max(0.0, min(1.0, score)), reasons, cautions
    return 0.6, reasons, cautions


def _activity_score(activity_level: Optional[str], away_hours: Optional[int], pet: Dict[str, Any], traits: Dict[str, Any]) -> Tuple[float, List[str], List[str]]:
    reasons: List[str] = []
    cautions: List[str] = []
    text = traits["text"]
    if not activity_level and away_hours is None:
        return 0.55, reasons, cautions
    score = 0.5
    pet_active = _contains_any(text, ["active", "energetic", "playful", "needs exercise", "outgoing"])
    pet_calm = _contains_any(text, ["calm", "gentle", "quiet", "laid back", "easygoing"])
    if activity_level == "calm":
        if pet_calm:
            score += 0.3
            reasons.append("Matches a calmer, lower-maintenance lifestyle")
        if pet_active:
            score -= 0.15
            cautions.append("May feel a little energetic if you prefer a calm companion")
    elif activity_level == "active":
        if pet_active:
            score += 0.3
            reasons.append("Matches your preference for an active companion")
        if pet_calm:
            score -= 0.1
            cautions.append("May be calmer than your stated activity preference")
    else:
        score += 0.1 if pet_active or pet_calm else 0.0

    if away_hours is not None:
        if away_hours >= 6 and pet_active:
            score -= 0.25
            cautions.append("Needs more companionship and exercise than a long-away schedule may allow")
        elif away_hours <= 2 and pet_calm:
            score += 0.1
            reasons.append("Fits a schedule with plenty of at-home time")
        elif away_hours <= 4 and not pet_active:
            score += 0.05
    return max(0.0, min(1.0, score)), reasons, cautions


def _experience_score(experience_level: Optional[str], pet: Dict[str, Any], traits: Dict[str, Any]) -> Tuple[float, List[str], List[str]]:
    reasons: List[str] = []
    cautions: List[str] = []
    text = traits["text"]
    score = 0.55
    beginner_friendly = _contains_any(text, ["beginner friendly", "easy to train", "gentle", "friendly", "social", "low maintenance", "easygoing", "calm"])
    if experience_level == "first-time":
        if beginner_friendly:
            score += 0.3
            reasons.append("Looks beginner-friendly for a first-time owner")
        else:
            score -= 0.1
            cautions.append("May need a bit more training or routine than a first-time owner usually wants")
    elif experience_level == "intermediate":
        score += 0.1 if beginner_friendly else 0.0
    elif experience_level == "experienced":
        score += 0.1
    return max(0.0, min(1.0, score)), reasons, cautions


def _family_score(has_kids: Optional[bool], pet: Dict[str, Any], traits: Dict[str, Any]) -> Tuple[float, List[str], List[str]]:
    reasons: List[str] = []
    cautions: List[str] = []
    text = traits["text"]
    score = 0.55
    family_friendly = _contains_any(text, ["kid friendly", "children", "family", "gentle", "affectionate", "social", "patient", "good with kids"])
    if has_kids is True:
        if family_friendly:
            score += 0.3
            reasons.append("Described as good with children or family homes")
        else:
            score -= 0.1
            cautions.append("No strong kid-friendly signals, so supervision matters")
    elif has_kids is False:
        score += 0.05
    return max(0.0, min(1.0, score)), reasons, cautions


def _other_pets_score(has_other_pets: Optional[bool], pet: Dict[str, Any], traits: Dict[str, Any]) -> Tuple[float, List[str], List[str]]:
    reasons: List[str] = []
    cautions: List[str] = []
    text = traits["text"]
    score = 0.55
    pet_friendly = _contains_any(text, ["good with other pets", "good with dogs", "good with cats", "social", "friendly", "pack", "playful"])
    if has_other_pets is True:
        if pet_friendly:
            score += 0.25
            reasons.append("Looks comfortable around other pets")
        else:
            score -= 0.1
            cautions.append("May need a slow introduction if you already have pets")
    return max(0.0, min(1.0, score)), reasons, cautions


def _budget_score(budget_range: Optional[str], pet: Dict[str, Any], traits: Dict[str, Any]) -> Tuple[float, List[str], List[str]]:
    reasons: List[str] = []
    cautions: List[str] = []
    fee = _safe_int(pet.get("adoption_fee"), 0)
    grooming_keywords = _contains_any(traits["text"], ["low grooming", "easy to groom", "short coat", "low shedding", "hypoallergenic"])
    score = 0.6
    if budget_range == "low":
        if fee <= 300:
            score += 0.25
            reasons.append("Fits a lower adoption-fee budget")
        elif fee <= 700:
            score += 0.1
        else:
            score -= 0.15
            cautions.append("Adoption fee is above a low-budget preference")
        if grooming_keywords:
            score += 0.1
            reasons.append("Likely lower maintenance")
    elif budget_range == "medium":
        if fee <= 700:
            score += 0.18
            reasons.append("Fits a moderate adoption budget")
        elif fee > 1200:
            score -= 0.1
            cautions.append("Higher adoption fee than a mid-range budget usually suggests")
    elif budget_range == "high":
        score += 0.05
    return max(0.0, min(1.0, score)), reasons, cautions


def _size_score(preferred_size: Optional[str], pet: Dict[str, Any], traits: Dict[str, Any]) -> Tuple[float, List[str], List[str]]:
    reasons: List[str] = []
    cautions: List[str] = []
    size = traits["size"] or _normalize_size(pet.get("size"))
    score = 0.55
    if not preferred_size:
        return score, reasons, cautions
    if size == preferred_size:
        score += 0.35
        reasons.append(f"Matches your preferred size: {preferred_size}")
    elif {size, preferred_size} <= {"small", "medium"}:
        score += 0.15
        reasons.append("Close to your preferred size")
    else:
        score -= 0.1
        cautions.append("Size is a less direct match than preferred")
    return max(0.0, min(1.0, score)), reasons, cautions


def _species_score(preferred_species: Optional[str], pet: Dict[str, Any], traits: Dict[str, Any]) -> Tuple[float, List[str], List[str]]:
    reasons: List[str] = []
    cautions: List[str] = []
    species = traits["species"]
    score = 0.55
    if not preferred_species:
        return score, reasons, cautions
    if preferred_species == "other":
        score += 0.15
        reasons.append("You chose an open species preference")
    elif species == preferred_species:
        score += 0.3
        reasons.append(f"Matches your preferred species: {preferred_species}")
    else:
        score -= 0.1
        cautions.append("Species differs from your stated preference")
    return max(0.0, min(1.0, score)), reasons, cautions


def _grooming_score(grooming_tolerance: Optional[str], pet: Dict[str, Any], traits: Dict[str, Any]) -> Tuple[float, List[str], List[str]]:
    reasons: List[str] = []
    cautions: List[str] = []
    text = traits["text"]
    low_grooming = _contains_any(text, ["low grooming", "easy to groom", "short coat", "short-haired", "low shedding"])
    high_grooming = _contains_any(text, ["high grooming", "needs grooming", "long coat", "long-haired", "regular grooming", "professional grooming"])
    score = 0.55
    if grooming_tolerance == "low":
        if low_grooming:
            score += 0.25
            reasons.append("Low grooming needs match your preference")
        if high_grooming:
            score -= 0.2
            cautions.append("This pet may need more grooming than you prefer")
    elif grooming_tolerance == "moderate":
        score += 0.05 if low_grooming or high_grooming else 0.0
    elif grooming_tolerance == "high":
        score += 0.05
    return max(0.0, min(1.0, score)), reasons, cautions


def _allergy_score(allergy_sensitivity: Optional[bool], pet: Dict[str, Any], traits: Dict[str, Any]) -> Tuple[float, List[str], List[str]]:
    if not allergy_sensitivity:
        return 0.55, [], []
    text = traits["text"]
    low_allergen = _contains_any(text, ["hypoallergenic", "low shedding", "short coat", "dander friendly"])
    score = 0.45 + (0.35 if low_allergen else -0.1)
    reasons = ["Lower shedding is helpful for allergy sensitivity"] if low_allergen else []
    cautions = [] if low_allergen else ["No strong hypoallergenic signals, so allergy sensitivity may be a concern"]
    return max(0.0, min(1.0, score)), reasons, cautions


def _affinity_score(profile: Dict[str, Counter], pet: Dict[str, Any], traits: Dict[str, Any]) -> Tuple[float, List[str]]:
    reasons: List[str] = []
    score = 0.5
    species_pref = _pick_top(profile.get("species", Counter()))
    size_pref = _pick_top(profile.get("size", Counter()))
    breed_pref = _pick_top(profile.get("breed", Counter()))
    if species_pref and traits["species"] == species_pref:
        score += 0.2
        reasons.append("Similar to pets you have saved or engaged with before")
    if size_pref and traits["size"] == size_pref:
        score += 0.1
    if breed_pref and breed_pref in traits["text"]:
        score += 0.15
    return max(0.0, min(1.0, score)), reasons


def _summarize_match(profile: Dict[str, Any], match: Dict[str, Any]) -> str:
    reasons = match.get("reasons", [])
    if reasons:
        return "; ".join(reasons[:3])
    return "Best overall lifestyle fit from the available pet profiles."


def _build_summary(profile: Dict[str, Any], matches: Sequence[Dict[str, Any]]) -> str:
    if not matches:
        return "No pets matched your preferences closely enough to recommend right now."
    top = matches[0]
    second = matches[1] if len(matches) > 1 else None
    summary_bits = [
        f"Top match: {top['pet'].get('name', 'this pet')} ({top['score']}%)",
        _summarize_match(profile, top),
    ]
    if second:
        summary_bits.append(f"Runner-up: {second['pet'].get('name', 'another pet')} ({second['score']}%)")
    if profile.get("home_type"):
        summary_bits.append(f"Matched against your {profile['home_type']} home preference")
    return ". ".join(summary_bits) + "."


def score_pet(pet: Dict[str, Any], profile: Dict[str, Any], affinity_profile: Optional[Dict[str, Counter]] = None) -> Dict[str, Any]:
    traits = _pet_traits(pet)
    components: List[Dict[str, Any]] = []

    breed_score, breed_reason = _breed_match_score(profile.get("preferred_breed"), traits["text"])
    if breed_reason:
        components.append(_score_component("breed", 8, breed_score, breed_reason, None if breed_score >= 0.7 else "Breed match is partial"))
    else:
        components.append(_score_component("breed", 8, breed_score))

    age_score, age_reason, age_caution = _age_match_score(profile.get("preferred_age"), traits["age"])
    components.append(_score_component("age", 8, age_score, age_reason, age_caution))

    home_score, home_reasons, home_cautions = _home_score(profile.get("home_type"), pet, traits)
    components.append(_score_component("home", 20, home_score, home_reasons[0] if home_reasons else None, home_cautions[0] if home_cautions else None))

    activity_score, activity_reasons, activity_cautions = _activity_score(profile.get("activity_level"), profile.get("away_hours_per_day"), pet, traits)
    components.append(_score_component("activity", 15, activity_score, activity_reasons[0] if activity_reasons else None, activity_cautions[0] if activity_cautions else None))

    experience_score, exp_reasons, exp_cautions = _experience_score(profile.get("experience_level"), pet, traits)
    components.append(_score_component("experience", 10, experience_score, exp_reasons[0] if exp_reasons else None, exp_cautions[0] if exp_cautions else None))

    family_score, family_reasons, family_cautions = _family_score(profile.get("has_kids"), pet, traits)
    components.append(_score_component("family", 10, family_score, family_reasons[0] if family_reasons else None, family_cautions[0] if family_cautions else None))

    pets_score, pets_reasons, pets_cautions = _other_pets_score(profile.get("has_other_pets"), pet, traits)
    components.append(_score_component("other_pets", 10, pets_score, pets_reasons[0] if pets_reasons else None, pets_cautions[0] if pets_cautions else None))

    budget_score, budget_reasons, budget_cautions = _budget_score(profile.get("budget_range"), pet, traits)
    components.append(_score_component("budget", 6, budget_score, budget_reasons[0] if budget_reasons else None, budget_cautions[0] if budget_cautions else None))

    size_score, size_reasons, size_cautions = _size_score(profile.get("preferred_size"), pet, traits)
    components.append(_score_component("size", 8, size_score, size_reasons[0] if size_reasons else None, size_cautions[0] if size_cautions else None))

    grooming_score, grooming_reasons, grooming_cautions = _grooming_score(profile.get("grooming_tolerance"), pet, traits)
    components.append(_score_component("grooming", 5, grooming_score, grooming_reasons[0] if grooming_reasons else None, grooming_cautions[0] if grooming_cautions else None))

    allergy_score, allergy_reasons, allergy_cautions = _allergy_score(profile.get("allergy_sensitivity"), pet, traits)
    components.append(_score_component("allergy", 5, allergy_score, allergy_reasons[0] if allergy_reasons else None, allergy_cautions[0] if allergy_cautions else None))

    if affinity_profile is not None:
        affinity_score, affinity_reasons = _affinity_score(affinity_profile, pet, traits)
        components.append(_score_component("affinity", 5, affinity_score, affinity_reasons[0] if affinity_reasons else None, None))

    total_weight = sum(component["weight"] for component in components)
    weighted_score = sum(component["weight"] * component["value"] for component in components)
    score = round((weighted_score / total_weight) * 100) if total_weight else 0
    score = max(0, min(100, score))

    reasons: List[str] = []
    cautions: List[str] = []
    for component in components:
        if component.get("reason"):
            reasons.append(component["reason"])
        if component.get("caution"):
            cautions.append(component["caution"])
    if not reasons:
        reasons.append("Balanced overall fit across your stated preferences")
    if traits["species"] == "dog" and profile.get("home_type") == "apartment" and traits["size"] in {"large", "xlarge"}:
        cautions.append("This pet may need more exercise than a small indoor space can comfortably provide")
    if profile.get("preferred_species") == "other":
        reasons.append("You are open to more than one species, which broadens the match")
    return {
        "pet": pet,
        "score": score,
        "rank": 0,  # filled by caller
        "reasons": reasons[:6],
        "cautions": cautions[:4],
        "highlights": reasons[:3],
        "compatibility_breakdown": [
            {
                "label": component["label"],
                "score": round(component["value"] * 100),
                "weight": component["weight"],
                "reason": component.get("reason"),
                "caution": component.get("caution"),
            }
            for component in sorted(components, key=lambda item: item["weight"], reverse=True)[:6]
        ],
        "components": components,
    }


async def build_recommendations(
    pets: Sequence[Dict[str, Any]],
    request: Any,
    user_context: Optional[Dict[str, Any]] = None,
    favorite_pets: Optional[Sequence[Dict[str, Any]]] = None,
    adoption_history: Optional[Sequence[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    profile = normalize_quiz_profile(request)
    affinity_profile = _favorite_profile(favorite_pets or [], adoption_history or [])
    ranked = [score_pet(pet, profile, affinity_profile if any(affinity_profile.values()) else None) for pet in pets]
    ranked.sort(key=lambda item: item["score"], reverse=True)
    for idx, item in enumerate(ranked, start=1):
        item["rank"] = idx
    top = ranked[:10]
    return {
        "matches": top,
        "recommendations": [item["pet"] for item in top[:3]],
        "summary": _build_summary(profile, top),
        "profile": profile,
        "highlights": [item.get("reasons", [])[0] for item in top[:3] if item.get("reasons")],
    }
