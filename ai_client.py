"""Gemini Vision API client for generating structured bug reports."""

import os
from PIL import Image
from google import genai
from google.genai import errors, types
from pydantic import ValidationError

from image_utils import prepare_image_for_ai
from prompts import SYSTEM_PROMPT, build_user_prompt
from report_formatter import BugReportData

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
REQUEST_TIMEOUT_MS = 45_000
PLACEHOLDER_KEY = "your_gemini_api_key_here"


class BugReportGenerationError(Exception):
    """User-friendly error raised when AI bug report generation fails."""


def get_configured_api_key(api_key: str | None = None) -> str:
    """Return a validated Gemini API key or raise a friendly error."""
    resolved = (api_key if api_key is not None else os.getenv("GEMINI_API_KEY", "")).strip()
    if not resolved or resolved == PLACEHOLDER_KEY:
        raise BugReportGenerationError(
            "Missing Gemini API key. Copy `.env.example` to `.env`, paste your "
            "GEMINI_API_KEY, save the file, and restart the app."
        )
    return resolved


def _translate_api_error(exc: errors.APIError, model_name: str) -> str:
    """Convert Gemini API errors into clear, beginner-friendly guidance."""
    code = getattr(exc, "code", None)
    if code in (401, 403):
        return (
            "Your Gemini API key was rejected (authentication failed). "
            "Please double-check GEMINI_API_KEY in your `.env` file."
        )
    if code == 429:
        return (
            "Gemini API rate limit or quota reached. Please wait a moment and try again, "
            "or check your Gemini API usage quota."
        )
    if code == 404:
        return (
            f"The Gemini model `{model_name}` was not found or is unavailable for your API key. "
            f"Check GEMINI_MODEL in `.env` or use `{DEFAULT_GEMINI_MODEL}`."
        )
    if code and code >= 500:
        return "Gemini's service encountered a temporary server error. Please try again shortly."
    return f"Gemini API request failed (status {code or 'unknown'}). Please try again."


def generate_bug_report(
    image: Image.Image,
    bug_description: str,
    screenshot_filename: str | None = None,
    api_key: str | None = None,
    model: str | None = None,
    client: genai.Client | None = None,
) -> BugReportData:
    """Send the screenshot and bug description to Gemini and return structured data."""
    resolved_key = get_configured_api_key(api_key)
    resolved_model = (model or os.getenv("GEMINI_MODEL") or DEFAULT_GEMINI_MODEL).strip()

    image_bytes, mime_type = prepare_image_for_ai(image)
    user_prompt = build_user_prompt(
        bug_description=bug_description,
        screenshot_filename=screenshot_filename,
    )

    active_client = client or genai.Client(
        api_key=resolved_key,
        http_options=types.HttpOptions(timeout=REQUEST_TIMEOUT_MS),
    )

    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        temperature=0.2,
        response_mime_type="application/json",
        response_schema=BugReportData,
    )

    try:
        response = active_client.models.generate_content(
            model=resolved_model,
            contents=[
                user_prompt,
                types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
            ],
            config=config,
        )
    except errors.APIError as exc:
        raise BugReportGenerationError(_translate_api_error(exc, resolved_model)) from exc
    except TimeoutError as exc:
        raise BugReportGenerationError(
            "The request to Gemini timed out. Check your internet connection and try again."
        ) from exc
    except Exception as exc:
        raise BugReportGenerationError(
            f"Could not reach Gemini ({type(exc).__name__}). Check your internet connection and try again."
        ) from exc

    parsed = getattr(response, "parsed", None)
    if isinstance(parsed, BugReportData):
        return parsed

    raw_text = (getattr(response, "text", None) or "").strip()
    if not raw_text:
        raise BugReportGenerationError(
            "Gemini returned an empty response. Please try again or add more detail to the description."
        )

    try:
        return BugReportData.model_validate_json(raw_text)
    except ValidationError as exc:
        raise BugReportGenerationError(
            "Gemini returned an unexpected format that could not be parsed. Please try again."
        ) from exc
