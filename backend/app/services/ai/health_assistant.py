from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Sequence, Tuple


EMERGENCY_FLAGS = {
    "seizure",
    "convulsion",
    "unconscious",
    "collapsed",
    "not breathing",
    "breathing trouble",
    "difficulty breathing",
    "blue gums",
    "pale gums",
    "poison",
    "toxin",
    "choking",
    "cannot stand",
    "hit by car",
    "trauma",
    "bloated",
    "bloat",
    "vomiting blood",
    "blood in vomit",
    "severe bleeding",
    "severe pain",
}

URGENT_FLAGS = {
    "vomit",
    "diarrhea",
    "fever",
    "lethargic",
    "lethargy",
    "not eating",
    "loss of appetite",
    "appetite loss",
    "cough",
    "limping",
    "pain",
    "straining",
    "swelling",
    "eye discharge",
    "ear discharge",
    "itch",
    "itching",
}

LOW_FLAGS = {
    "mild",
    "slight",
    "occasional",
    "mild itching",
    "soft stool",
    "sneeze",
}


def _clean_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip().lower())


def _contains_any(text: str, terms: Sequence[str]) -> bool:
    return any(term in text for term in terms)


def _urgency_from_severity(severity_level: Optional[str]) -> Optional[str]:
    text = _clean_text(severity_level)
    if not text:
        return None
    if text in {"critical", "severe", "immediate", "emergency"}:
        return "immediate"
    if text in {"urgent", "high"}:
        return "urgent"
    if text in {"moderate", "medium"}:
        return "moderate"
    return "low"


def _determine_urgency(symptoms_text: str, severity_level: Optional[str], duration_hours: Optional[int]) -> Tuple[str, int, List[str], List[str]]:
    text = _clean_text(symptoms_text)
    urgency = _urgency_from_severity(severity_level) or "low"
    urgency_score = 25 if urgency == "low" else 55 if urgency == "moderate" else 75 if urgency == "urgent" else 92
    concerns: List[str] = []
    actions: List[str] = []

    if _contains_any(text, list(EMERGENCY_FLAGS)):
        urgency = "immediate"
        urgency_score = max(urgency_score, 95)
        concerns.extend([
            "Possible emergency condition",
            "Potential airway, toxin, trauma, or severe GI concern",
        ])
        actions.extend([
            "Go to an emergency veterinarian now",
            "Keep the pet calm and avoid food or medication unless a vet instructs you otherwise",
        ])
    elif _contains_any(text, list(URGENT_FLAGS)):
        if duration_hours is not None and duration_hours >= 12:
            urgency = "urgent"
            urgency_score = max(urgency_score, 72)
        else:
            urgency = "moderate"
            urgency_score = max(urgency_score, 58)
        concerns.extend([
            "Possible stomach upset, infection, inflammation, pain, or allergy",
        ])
        actions.extend([
            "Book a veterinary visit soon",
            "Offer fresh water and monitor eating, drinking, and energy",
        ])
    else:
        if duration_hours is not None and duration_hours >= 24:
            urgency = "moderate"
            urgency_score = max(urgency_score, 52)
        concerns.append("Minor or unclear issue that still deserves observation")
        actions.extend([
            "Monitor your pet closely for the next 12 to 24 hours",
            "Schedule a routine vet visit if the symptom does not improve",
        ])

    if duration_hours is not None:
        if duration_hours >= 48 and urgency != "immediate":
            urgency = "urgent"
            urgency_score = max(urgency_score, 68)
            concerns.append("Symptoms have persisted long enough to justify a prompt exam")
        elif duration_hours <= 6 and urgency == "low" and _contains_any(text, list(LOW_FLAGS)):
            urgency_score = min(urgency_score, 35)

    return urgency, min(100, urgency_score), concerns, actions


def build_health_guidance(request: Any) -> Dict[str, Any]:
    symptoms = _clean_text(getattr(request, "symptoms", ""))
    pet_type = _clean_text(getattr(request, "pet_type", "pet")) or "pet"
    breed = _clean_text(getattr(request, "breed", None))
    pet_age = getattr(request, "pet_age", None)
    duration_hours = getattr(request, "symptom_duration_hours", None)
    severity_level = getattr(request, "severity_level", None)
    appetite_change = _clean_text(getattr(request, "appetite_change", None))
    activity_change = _clean_text(getattr(request, "activity_change", None))
    additional_notes = _clean_text(getattr(request, "additional_notes", None))

    urgency, urgency_score, concerns, actions = _determine_urgency(symptoms, severity_level, duration_hours)

    if appetite_change in {"reduced", "low", "none", "not eating"}:
        concerns.append("Reduced appetite can make dehydration or systemic illness more important")
        if urgency == "low":
            urgency = "moderate"
            urgency_score = max(urgency_score, 55)
    if activity_change in {"low", "lethargic", "tired", "sleepy"}:
        concerns.append("Low energy may indicate pain, fever, or illness")
        urgency_score = max(urgency_score, 58)
        if urgency == "low":
            urgency = "moderate"
    if breed:
        concerns.append(f"Breed note: {breed.title()} may influence risk, but not enough to diagnose")
    if pet_age is not None and pet_age >= 10 and urgency in {"moderate", "urgent"}:
        concerns.append("Older pets can decompensate faster, so watch closely")
    if additional_notes:
        concerns.append("Additional details were included in your assessment")

    if urgency == "immediate":
        immediate_actions = [
            "Seek urgent veterinary care immediately",
            "Call the nearest emergency clinic if available",
            "Do not delay for online advice alone",
        ]
        when_to_visit = "Now"
    elif urgency == "urgent":
        immediate_actions = [
            "Book a same-day veterinary appointment",
            "Limit activity and keep water available",
            "Monitor for worsening symptoms",
        ]
        when_to_visit = "Today"
    elif urgency == "moderate":
        immediate_actions = [
            "Arrange a routine veterinary visit within 24 hours if symptoms continue",
            "Watch appetite, hydration, energy, and bathroom habits",
            "Keep notes on symptom timing and severity",
        ]
        when_to_visit = "Within 24 hours if not improving"
    else:
        immediate_actions = [
            "Provide quiet rest and fresh water",
            "Observe for any worsening or new symptoms",
            "Use a routine vet visit if the issue lasts more than a day",
        ]
        when_to_visit = "If symptoms worsen or persist"

    possible_concerns = list(dict.fromkeys(concerns[:4] or ["General discomfort or a minor self-limited issue"]))
    disclaimer = "This is general guidance only and is not a medical diagnosis. Please consult a licensed veterinarian. Seek urgent care if symptoms are severe or worsening."
    summary = f"{urgency.title()} guidance for a {pet_type} with reported symptoms."

    prediction = "\n".join(
        [
            f"Summary: {summary}",
            f"Urgency level: {urgency}",
            "Possible concerns:",
            *[f"- {item}" for item in possible_concerns],
            "Immediate care suggestions:",
            *[f"- {item}" for item in immediate_actions],
            f"When to visit a vet: {when_to_visit}",
            f"Safety disclaimer: {disclaimer}",
        ]
    )

    return {
        "summary": summary,
        "urgency_level": urgency,
        "urgency_score": urgency_score,
        "possible_concerns": possible_concerns,
        "immediate_actions": immediate_actions,
        "when_to_visit_vet": when_to_visit,
        "disclaimer": disclaimer,
        "prediction": prediction,
        "structured": {
            "pet_type": pet_type,
            "breed": breed or None,
            "pet_age": pet_age,
            "symptoms": symptoms,
            "duration_hours": duration_hours,
            "severity_level": severity_level,
            "appetite_change": appetite_change or None,
            "activity_change": activity_change or None,
            "additional_notes": additional_notes or None,
        },
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
