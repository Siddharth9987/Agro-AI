import json
import re
from typing import Dict, List
from app.schemas.incidents import (
    VALID_CATEGORIES,
    VALID_SEVERITIES,
    AiClassificationResult,
)
from app.services.qwen_client import _call_active_llm, is_ollama_active, is_qwen_cloud_active

SAFETY_KEYWORDS: Dict[str, List[str]] = {
    "human_health": [
        "hospital", "doctor", "medical", "skin", "rash", "eye", "inhaled",
        "breathing", "nausea", "dizziness", "poison", "exposure", "burn",
    ],
    "animal_safety": [
        "livestock", "cattle", "bee", "bees", "pollinator", "fish", "bird",
        "animal", "dog", "poultry", "mortality",
    ],
    "environmental_safety": [
        "waterway", "river", "stream", "pond", "groundwater", "runoff",
        "spill", "leak", "drift", "contamination",
    ],
    "crop_safety": [
        "phytotoxicity", "leaf burn", "necrosis", "stunting", "crop damage",
        "crop loss", "wilting", "chlorosis",
    ],
}


def detect_safety_flags(text: str) -> List[str]:
    lower = (text or "").lower()
    flags: List[str] = []
    for flag_name, keywords in SAFETY_KEYWORDS.items():
        if any(re.search(rf"\b{re.escape(kw)}\b", lower) for kw in keywords):
            flags.append(flag_name)
    return flags


def classify_complaint_with_ai(
    *,
    description: str,
    product_name: str = "",
    batch_lot_number: str = "",
    crop: str = "",
    region: str = "",
    incident_date: str = "",
) -> AiClassificationResult:
    """
    Classify a customer complaint using Ollama Qwen3 1.7B + deterministic safety guardrails.
    Never invents facts or declares an incident medically safe.
    """
    combined_text = f"{description}\nProduct: {product_name} | Batch: {batch_lot_number} | Crop: {crop} | Region: {region}"
    safety_flags = detect_safety_flags(combined_text)
    urgent = any(f in ("human_health", "animal_safety", "environmental_safety") for f in safety_flags)

    # Identify missing core fields deterministically
    missing_fields: List[str] = []
    if not product_name.strip():
        missing_fields.append("Product name")
    if not batch_lot_number.strip():
        missing_fields.append("Batch / lot number")
    if not incident_date.strip():
        missing_fields.append("Incident date")
    if not crop.strip():
        missing_fields.append("Affected crop")

    if not is_ollama_active() and not is_qwen_cloud_active():
        suggested_sev = "critical" if "human_health" in safety_flags else ("high" if urgent else "medium")
        return AiClassificationResult(
            category="adverse_event" if "human_health" in safety_flags else (
                "environmental_concern" if "environmental_safety" in safety_flags else "other"
            ),
            suggested_severity=suggested_sev,
            summary=description[:220],
            extracted_entities={
                "product": product_name or None,
                "batch_lot": batch_lot_number or None,
                "crop": crop or None,
                "region": region or None,
                "incident_date": incident_date or None,
            },
            symptoms=[],
            missing_information=missing_fields,
            safety_flags=safety_flags,
            urgent_review_required=urgent,
            reasoning="Manual triage active (AI provider unavailable). Deterministic safety keyword check applied.",
            ai_mode="unavailable",
        )

    system_prompt = (
        "You are an agrochemical stewardship & complaint triage engine.\n"
        f"Allowed categories: {', '.join(VALID_CATEGORIES)}.\n"
        f"Allowed severities: {', '.join(VALID_SEVERITIES)}.\n"
        "Strict Rules:\n"
        "- Extract ONLY facts explicitly stated in the complaint.\n"
        "- NEVER declare an incident safe or medically diagnose anyone.\n"
        "- Return ONLY valid JSON with keys: category (string), suggested_severity (string), "
        "summary (string, max 2 sentences), extracted_entities (object with product, batch_lot, crop, region, incident_date), "
        "symptoms (array of strings), missing_information (array of strings), reasoning (string)."
    )
    user_prompt = (
        f"Complaint Description: {description}\n"
        f"Reported Product: {product_name or 'Not provided'}\n"
        f"Reported Batch/Lot: {batch_lot_number or 'Not provided'}\n"
        f"Reported Crop: {crop or 'Not provided'}\n"
        f"Region: {region or 'Not provided'}\n"
        f"Incident Date: {incident_date or 'Not provided'}"
    )

    try:
        raw, mode = _call_active_llm(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ]
        )
        cleaned = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        parsed = json.loads(cleaned)

        cat = str(parsed.get("category", "other")).lower().strip()
        if cat not in VALID_CATEGORIES:
            cat = "other"

        sev = str(parsed.get("suggested_severity", "medium")).lower().strip()
        if sev not in VALID_SEVERITIES:
            sev = "medium"

        # Enforce safety guardrail floor
        if "human_health" in safety_flags:
            sev = "critical"
        elif urgent and sev in ("low", "medium"):
            sev = "high"

        llm_missing = [str(x) for x in (parsed.get("missing_information") or [])]
        merged_missing = list(dict.fromkeys(missing_fields + llm_missing))

        return AiClassificationResult(
            category=cat,
            suggested_severity=sev,
            summary=str(parsed.get("summary") or description[:220]),
            extracted_entities=parsed.get("extracted_entities") if isinstance(parsed.get("extracted_entities"), dict) else {},
            symptoms=[str(s) for s in (parsed.get("symptoms") or [])],
            missing_information=merged_missing,
            safety_flags=safety_flags,
            urgent_review_required=urgent or sev in ("high", "critical"),
            reasoning=str(parsed.get("reasoning") or "Classified via local Qwen3 1.7B."),
            ai_mode=mode,
        )
    except Exception:
        suggested_sev = "critical" if "human_health" in safety_flags else ("high" if urgent else "medium")
        return AiClassificationResult(
            category="other",
            suggested_severity=suggested_sev,
            summary=description[:220],
            extracted_entities={
                "product": product_name or None,
                "batch_lot": batch_lot_number or None,
            },
            symptoms=[],
            missing_information=missing_fields,
            safety_flags=safety_flags,
            urgent_review_required=urgent,
            reasoning="AI classification failed or timed out; deterministic safety rules applied.",
            ai_mode="unavailable",
        )
