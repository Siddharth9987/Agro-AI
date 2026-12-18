import json
import logging
import re
from typing import Any, Dict, List, Tuple
import httpx

from app.core.config import get_settings

logger = logging.getLogger("agroai.ai")
settings = get_settings()

NOT_FOUND_TEXT = "Not found in the provided document."

REGULATORY_GLOSSARY: Dict[str, str] = {
    "PHI": "Pre-Harvest Interval",
    "MRL": "Maximum Residue Limit",
    "SC": "Suspension Concentrate",
    "SL": "Soluble Concentrate",
    "EC": "Emulsifiable Concentrate",
    "WG": "Water-Dispersible Granules",
    "WDG": "Water-Dispersible Granules",
}

GLOSSARY_TEXT = "\n".join(f"- {k} = {v}" for k, v in REGULATORY_GLOSSARY.items())


def _strip_thinking_tags(text: str) -> str:
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


def is_ollama_active() -> bool:
    return settings.AI_PROVIDER.strip().lower() == "ollama" and bool(settings.OLLAMA_BASE_URL.strip())


def is_groq_active() -> bool:
    return (
        settings.AI_PROVIDER.strip().lower() == "groq"
        and bool(settings.GROQ_API_BASE_URL.strip() and settings.GROQ_API_KEY.strip())
    )


# Backward-compatible alias for existing module imports
is_qwen_cloud_active = is_groq_active


def get_active_provider_metadata() -> Dict[str, Any]:
    provider = settings.AI_PROVIDER.strip().lower()
    if provider == "ollama" and settings.OLLAMA_BASE_URL.strip():
        return {
            "provider": "ollama",
            "model": settings.OLLAMA_MODEL.strip() or "qwen3:1.7b",
            "is_cloud": False,
        }
    if provider == "groq" and settings.GROQ_API_BASE_URL.strip():
        return {
            "provider": "groq",
            "model": settings.GROQ_MODEL.strip() or "openai/gpt-oss-120b",
            "is_cloud": True,
        }
    return {"provider": "demo", "model": "heuristic-fallback", "is_cloud": False}


def check_ai_health() -> Dict[str, Any]:
    """Check active AI provider connectivity and model availability."""
    provider = settings.AI_PROVIDER.strip().lower()

    if provider == "ollama" and settings.OLLAMA_BASE_URL.strip():
        base = settings.OLLAMA_BASE_URL.rstrip("/")
        model_name = settings.OLLAMA_MODEL.strip() or "qwen3:1.7b"
        try:
            with httpx.Client(timeout=2.5) as client:
                resp = client.get(f"{base}/api/tags")
            if resp.status_code != 200:
                return {
                    "provider": "ollama",
                    "model": model_name,
                    "connected": False,
                    "status": "unavailable",
                    "label": "Local AI Unavailable",
                    "message": f"Ollama returned HTTP {resp.status_code}.",
                }
            models = [m.get("name", "") for m in resp.json().get("models", [])]
            has_model = any(m == model_name or m.startswith(f"{model_name}:") for m in models)
            if not has_model:
                return {
                    "provider": "ollama",
                    "model": model_name,
                    "connected": False,
                    "status": "unavailable",
                    "label": "Local AI Model Missing",
                    "message": f"Ollama is running, but model '{model_name}' was not found.",
                }
            return {
                "provider": "ollama",
                "model": model_name,
                "connected": True,
                "status": "live_local_ai",
                "label": "LIVE LOCAL AI",
                "message": f"Connected to local Ollama ({model_name}).",
            }
        except (httpx.TimeoutException, httpx.ConnectError, Exception) as exc:
            return {
                "provider": "ollama",
                "model": model_name,
                "connected": False,
                "status": "unavailable",
                "label": "Local AI Unavailable",
                "message": f"Cannot reach Ollama at {base}: {exc}",
            }

    if provider == "groq":
        model_name = settings.GROQ_MODEL.strip() or "openai/gpt-oss-120b"
        if not settings.GROQ_API_BASE_URL.strip() or not settings.GROQ_API_KEY.strip():
            return {
                "provider": "groq",
                "model": model_name,
                "connected": False,
                "status": "unavailable",
                "label": "Groq AI Not Configured",
                "message": "GROQ_API_KEY is missing in backend environment configuration.",
            }
        base = settings.GROQ_API_BASE_URL.rstrip("/")
        try:
            with httpx.Client(timeout=5.0) as client:
                resp = client.get(
                    f"{base}/models",
                    headers={"Authorization": f"Bearer {settings.GROQ_API_KEY}"},
                )
            if resp.status_code in (401, 403):
                return {
                    "provider": "groq",
                    "model": model_name,
                    "connected": False,
                    "status": "unavailable",
                    "label": "Groq AI Auth Failed",
                    "message": f"Groq API rejected credentials (HTTP {resp.status_code}).",
                }
            if resp.status_code == 429:
                return {
                    "provider": "groq",
                    "model": model_name,
                    "connected": False,
                    "status": "unavailable",
                    "label": "Groq AI Rate Limited",
                    "message": "Groq API rate limit exceeded (HTTP 429).",
                }
            if resp.status_code >= 400:
                return {
                    "provider": "groq",
                    "model": model_name,
                    "connected": False,
                    "status": "unavailable",
                    "label": "Groq AI Error",
                    "message": f"Groq API returned HTTP {resp.status_code}.",
                }
            return {
                "provider": "groq",
                "model": model_name,
                "connected": True,
                "status": "live_cloud_ai",
                "label": "LIVE CLOUD AI",
                "message": f"Connected to GroqCloud ({model_name}).",
            }
        except httpx.TimeoutException:
            return {
                "provider": "groq",
                "model": model_name,
                "connected": False,
                "status": "unavailable",
                "label": "Groq AI Timeout",
                "message": "Groq AI health check timed out.",
            }
        except Exception:
            return {
                "provider": "groq",
                "model": model_name,
                "connected": False,
                "status": "unavailable",
                "label": "Groq AI Unreachable",
                "message": "Unable to reach GroqCloud endpoint.",
            }

    return {
        "provider": "demo",
        "model": "heuristic-fallback",
        "connected": False,
        "status": "demo_mode",
        "label": "DEMO MODE",
        "message": "No live AI provider configured; using deterministic demo mode.",
    }


def is_qwen_configured() -> bool:
    health = check_ai_health()
    return bool(health.get("connected"))


def _call_ollama_chat(messages: List[Dict[str, str]], temperature: float = 0.1) -> str:
    base = settings.OLLAMA_BASE_URL.rstrip("/")
    url = f"{base}/api/chat"
    payload = {
        "model": settings.OLLAMA_MODEL.strip() or "qwen3:1.7b",
        "messages": messages,
        "stream": False,
        "think": False,
        "options": {
            "temperature": temperature,
            "num_predict": min(settings.AI_MAX_TOKENS, 450),
            "repeat_penalty": 1.15,
        },
    }
    try:
        with httpx.Client(timeout=settings.AI_REQUEST_TIMEOUT_SECONDS) as client:
            resp = client.post(url, json=payload)
    except httpx.TimeoutException as exc:
        raise RuntimeError("Ollama request timed out.") from exc
    except httpx.ConnectError as exc:
        raise RuntimeError("Ollama service is unreachable.") from exc

    if resp.status_code != 200:
        raise RuntimeError(f"Ollama API error ({resp.status_code}).")
    data = resp.json()
    content = data.get("message", {}).get("content", "")
    return _strip_thinking_tags(content)


def _call_groq_chat(messages: List[Dict[str, str]], temperature: float = 0.1) -> str:
    base = settings.GROQ_API_BASE_URL.rstrip("/")
    url = f"{base}/chat/completions" if not base.endswith("/chat/completions") else base
    payload = {
        "model": settings.GROQ_MODEL.strip() or "openai/gpt-oss-120b",
        "messages": messages,
        "temperature": temperature,
        "max_tokens": settings.AI_MAX_TOKENS,
    }
    headers = {
        "Authorization": f"Bearer {settings.GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    try:
        with httpx.Client(timeout=settings.AI_REQUEST_TIMEOUT_SECONDS) as client:
            resp = client.post(url, headers=headers, json=payload)
    except httpx.TimeoutException as exc:
        raise RuntimeError("GroqCloud API request timed out.") from exc
    except httpx.ConnectError as exc:
        raise RuntimeError("GroqCloud API endpoint is unreachable.") from exc

    if resp.status_code in (401, 403):
        raise RuntimeError(f"GroqCloud API authentication failed ({resp.status_code}).")
    if resp.status_code == 429:
        raise RuntimeError("GroqCloud API rate limit exceeded (429).")
    if resp.status_code != 200:
        raise RuntimeError(f"GroqCloud API error ({resp.status_code}).")
    data = resp.json()
    return _strip_thinking_tags(data["choices"][0]["message"]["content"])


def _call_active_llm(messages: List[Dict[str, str]], temperature: float = 0.1) -> Tuple[str, str]:
    """Call the configured LLM provider and return (content, mode_tag)."""
    if is_ollama_active():
        return _call_ollama_chat(messages, temperature=temperature), "live_local_ai"
    if is_groq_active():
        return _call_groq_chat(messages, temperature=temperature), "live_cloud_ai"
    raise RuntimeError("No live AI provider configured.")


def _heuristic_extract(title: str, jurisdiction: str, pages: List[Tuple[int, str]]) -> Dict[str, Any]:
    """Deterministic pattern-based extraction for DEMO MODE fallback. Never invents missing values."""
    full_text = "\n".join(text for _, text in pages if text)

    def find_match(pattern: str, default: str = NOT_FOUND_TEXT) -> str:
        m = re.search(pattern, full_text, flags=re.IGNORECASE)
        return m.group(1).strip() if m else default

    product_name = find_match(r"product\s*name[:\-]\s*([^\n\r]{3,80})", NOT_FOUND_TEXT)
    raw_formulation = find_match(r"formulation(?:\s*type)?[:\-]\s*([^\n\r]{2,60})", NOT_FOUND_TEXT)
    if raw_formulation != NOT_FOUND_TEXT:
        code_upper = raw_formulation.strip().upper()
        if code_upper in REGULATORY_GLOSSARY and REGULATORY_GLOSSARY[code_upper].lower() not in raw_formulation.lower():
            formulation = f"{code_upper} ({REGULATORY_GLOSSARY[code_upper]})"
        else:
            formulation = raw_formulation
    else:
        formulation = NOT_FOUND_TEXT

    mrl = find_match(r"(?:MRL|maximum residue limit)[:\-]?\s*([^\n\r]{3,120})", NOT_FOUND_TEXT)
    phi = find_match(r"(?:PHI|pre-?harvest interval)[:\-]?\s*([^\n\r]{2,80})", NOT_FOUND_TEXT)

    ai_matches = re.findall(
        r"([A-Z][a-zA-Z0-9\-]{3,35})\s+(\d+(?:\.\d+)?\s*(?:g/L|g/kg|mg/kg|%\s*w/w|%\s*w/v|%))",
        full_text,
    )
    active_ingredients = [
        {"name": name, "concentration": conc.strip()} for name, conc in ai_matches[:6]
    ]

    hazards = re.findall(r"(H\d{3}[^\n\r]{0,90})", full_text)
    precautions = re.findall(r"(P\d{3}[^\n\r]{0,90})", full_text)
    refs = re.findall(
        r"((?:EPA|EU|EFSA|MAPA|CIBRC|40\s*CFR)\s*(?:Reg\.?|Regulation|No\.?)?\s*[A-Z0-9\-\/.]{3,25})",
        full_text,
    )

    return {
        "product_name": product_name,
        "active_ingredients": active_ingredients,
        "formulation": formulation,
        "mrl": mrl,
        "phi": phi,
        "hazard_statements": hazards[:6],
        "safety_precautions": precautions[:6],
        "regulatory_refs": list(dict.fromkeys(refs))[:5],
        "extraction_mode": "demo_mode",
    }


def extract_regulatory_fields(
    title: str,
    jurisdiction: str,
    pages: List[Tuple[int, str]],
) -> Dict[str, Any]:
    """Extract structured regulatory metadata via Ollama/Qwen or DEMO MODE fallback."""
    if not is_ollama_active() and not is_qwen_cloud_active():
        return _heuristic_extract(title, jurisdiction, pages)

    excerpt = "\n\n".join(
        f"[Page {p}]\n{txt[:2500]}" for p, txt in pages[:6] if txt
    )[:10000]

    system_prompt = (
        "You are an agrochemical regulatory document extraction engine.\n"
        f"Regulatory Terminology Glossary:\n{GLOSSARY_TEXT}\n\n"
        "Strict Rules:\n"
        "- Extract ONLY facts explicitly present in the provided text.\n"
        "- Preserve exact values and units (e.g., g/L, g/kg, mg/kg, % w/w, days).\n"
        f"- If a scalar field is absent, set it to \"{NOT_FOUND_TEXT}\". If a list field is absent, return [].\n"
        "- Never invent, guess, or assume missing regulatory information.\n"
        "- Return ONLY valid JSON with keys: product_name (string), "
        "active_ingredients (array of {name, concentration}), formulation (string), "
        "mrl (string), phi (string), hazard_statements (array of strings), "
        "safety_precautions (array of strings), regulatory_refs (array of strings)."
    )
    user_prompt = f"Document Title: {title}\nJurisdiction: {jurisdiction}\n\n{excerpt}"

    try:
        raw, mode = _call_active_llm(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ]
        )
        cleaned = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        parsed = json.loads(cleaned)
        parsed["extraction_mode"] = mode
        return parsed
    except Exception as exc:
        logger.warning("Live AI extraction failed (%s); falling back to demo_mode.", exc)
        return _heuristic_extract(title, jurisdiction, pages)


def answer_regulatory_question(
    question: str,
    matched_snippets: List[Dict[str, Any]],
) -> Tuple[str, str]:
    """Answer a regulatory question strictly grounded in retrieved page snippets."""
    if not matched_snippets:
        health = check_ai_health()
        mode = health["status"] if health["connected"] else "demo_mode"
        return (
            "Explicitly Found Information:\n"
            f"- {NOT_FOUND_TEXT}\n\n"
            "Missing Information:\n"
            "- No indexed document pages contained sufficient evidence for this question.\n\n"
            "AI Interpretation:\n"
            "- Cannot provide a grounded answer without matching document evidence.",
            mode,
        )

    if not is_ollama_active() and not is_qwen_cloud_active():
        top = matched_snippets[0]
        return (
            "[DEMO MODE — Heuristic Match, Not Live AI Inference]\n\n"
            "Explicitly Found Information:\n"
            f"- [{top['document_title']}, Page {top['page_number']}]: \"{top['snippet']}\"\n\n"
            "Missing Information:\n"
            "- Live AI synthesis is unavailable in DEMO MODE; verify full document text.\n\n"
            "AI Interpretation:\n"
            "- Heuristic keyword match only; no live AI interpretation performed.",
            "demo_mode",
        )

    context_block = "\n\n".join(
        f"[Document: {item['document_title']} | Page {item['page_number']}]\n{item['snippet']}"
        for item in matched_snippets[:4]
    )
    qa_glossary = "\n".join(
        f"- {k} = {REGULATORY_GLOSSARY[k]}" for k in ("PHI", "MRL", "SC")
    )
    system_prompt = (
        "You are an agrochemical regulatory intelligence assistant.\n"
        f"Regulatory Terminology Glossary (use exact expansions):\n{qa_glossary}\n\n"
        "Strict Grounding Rules:\n"
        "1. Answer ONLY using facts explicitly stated in the provided excerpts.\n"
        "2. Never invent, extrapolate, expand abbreviations incorrectly, or assume missing information.\n"
        "3. Preserve exact values and units (e.g., g/L, mg/kg, % w/w, days).\n"
        "4. Include [Document Title, Page X] for every extracted fact.\n"
        f"5. Under Missing Information, list ONLY items asked in the Question that are absent from the excerpts (say \"{NOT_FOUND_TEXT}\" if missing, or \"None\" if all asked items were found).\n"
        "6. Keep each section concise (2-5 bullet points) and use these exact three headings:\n"
        "Explicitly Found Information:\n"
        "Missing Information:\n"
        "AI Interpretation:"
    )

    try:
        answer, mode = _call_active_llm(
            [
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": f"Question: {question}\n\nDocument Excerpts:\n{context_block}",
                },
            ]
        )
        return (answer.strip(), mode)
    except Exception as exc:
        logger.warning("Live AI Q&A failed (%s); falling back to demo_mode.", exc)
        top = matched_snippets[0]
        return (
            "[DEMO MODE — Fallback due to AI timeout/error]\n\n"
            "Explicitly Found Information:\n"
            f"- [{top['document_title']}, Page {top['page_number']}]: \"{top['snippet']}\"\n\n"
            "Missing Information:\n"
            "- Live AI response failed or timed out.\n\n"
            "AI Interpretation:\n"
            "- Returned raw document excerpt only; no live AI interpretation performed.",
            "demo_mode",
        )
