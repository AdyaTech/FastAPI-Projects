import json

from google import genai
from google.genai import types

from config import GEMINI_API_KEY, GEMINI_MODEL, MAX_ANALYSIS_CHARS
from models import AnalysisResult, ClauseAnalysis, RiskFlag, RiskLevel
from service.prompt import CONTRACT_ANALYSIS_PROMPT

_client = None


class AnalysisError(Exception):
    """The AI call failed or returned something we could not use."""


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        _client = genai.Client(api_key=GEMINI_API_KEY)
    return _client


def _level(value) -> RiskLevel:
    """Models sometimes answer 'High' or 'severe'; map anything unknown to medium."""
    try:
        return RiskLevel(str(value).strip().lower())
    except ValueError:
        return RiskLevel.MEDIUM


def _parse_json(raw: str) -> dict:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0]
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise AnalysisError("The AI returned a response that was not valid JSON. Please try again.") from exc
    if not isinstance(data, dict):
        raise AnalysisError("The AI returned an unexpected response shape. Please try again.")
    return data


async def analyze_contract(contract_id: str, text_content: str) -> AnalysisResult:
    prompt = CONTRACT_ANALYSIS_PROMPT.format(contract_text=text_content[:MAX_ANALYSIS_CHARS])

    try:
        response = await _get_client().aio.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        raw_text = response.text or ""
    except Exception as exc:
        raise AnalysisError(f"Gemini request failed: {exc}") from exc

    data = _parse_json(raw_text)

    try:
        return AnalysisResult(
            contract_id=contract_id,
            summary=data.get("summary", ""),
            contract_type=data.get("contract_type", "Unknown"),
            key_clauses=[ClauseAnalysis(**c) for c in data.get("key_clauses", [])],
            risk_flags=[
                RiskFlag(**{**r, "risk_level": _level(r.get("risk_level"))}) for r in data.get("risk_flags", [])
            ],
            overall_risk_level=_level(data.get("overall_risk_level", "low")),
            recommendations=[str(r) for r in data.get("recommendations", [])],
        )
    except (TypeError, ValueError) as exc:
        raise AnalysisError(f"The AI response was missing required fields: {exc}") from exc
