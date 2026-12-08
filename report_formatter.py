"""Structured bug report schema and Markdown formatter."""

import re
from pydantic import BaseModel, Field


class BugReportData(BaseModel):
    """Structured fields matching the 7 sections required by PRD.md."""

    title: str = Field(
        description="Short, clear bug title summarizing the observed issue."
    )
    problem_description: str = Field(
        description="Concise summary of the problem based only on user input and visible UI."
    )
    reproduction_steps: list[str] = Field(
        description=(
            "Ordered steps supplied by the user or directly visible in the screenshot. "
            "Do not invent unseen steps."
        )
    )
    expected_behaviour: str = Field(
        description=(
            "What the user stated should happen, or a note that expected behaviour "
            "was not explicitly provided."
        )
    )
    actual_behaviour: str = Field(
        description="What actually happened based on the user's description and screenshot."
    )
    evidence: list[str] = Field(
        description=(
            "Specific, directly observed visual facts from the screenshot "
            "(visible text, error messages, UI states) and user-provided facts."
        )
    )
    uncertainties: list[str] = Field(
        description=(
            "Missing information, unverified assumptions, or clearly labeled possible "
            "explanations that cannot be confirmed from the screenshot alone."
        )
    )


def _clean_text(value: str, fallback: str) -> str:
    """Return stripped text or a consistent fallback message."""
    cleaned = (value or "").strip()
    return cleaned if cleaned else fallback


def _format_ordered_list(items: list[str], fallback: str) -> str:
    """Render a non-empty numbered Markdown list or a fallback bullet."""
    cleaned_items = [item.strip() for item in items if item and item.strip()]
    if not cleaned_items:
        return f"1. {fallback}"
    return "\n".join(f"{idx}. {item}" for idx, item in enumerate(cleaned_items, start=1))


def _format_bullet_list(items: list[str], fallback: str) -> str:
    """Render a non-empty bulleted Markdown list or a fallback bullet."""
    cleaned_items = [item.strip() for item in items if item and item.strip()]
    if not cleaned_items:
        return f"- {fallback}"
    return "\n".join(f"- {item}" for item in cleaned_items)


def format_bug_report_markdown(
    report: BugReportData,
    screenshot_filename: str | None = None,
) -> str:
    """Format a `BugReportData` instance into a clean Markdown bug report."""
    title = _clean_text(report.title, "Untitled Bug Report")
    problem = _clean_text(
        report.problem_description,
        "No problem description was provided.",
    )
    steps = _format_ordered_list(
        report.reproduction_steps,
        "Reproduction steps were not provided and could not be determined from the screenshot alone.",
    )
    expected = _clean_text(
        report.expected_behaviour,
        "Not explicitly stated by the reporter (see Uncertainties).",
    )
    actual = _clean_text(
        report.actual_behaviour,
        "Not explicitly stated; see Evidence for what is visible in the screenshot.",
    )

    evidence_items = list(report.evidence)
    if screenshot_filename:
        evidence_items.insert(0, f"Uploaded screenshot: `{screenshot_filename}`")
    evidence = _format_bullet_list(
        evidence_items,
        "No specific visual evidence recorded.",
    )

    uncertainties = _format_bullet_list(
        report.uncertainties,
        "No uncertainties flagged by the AI; please verify all details manually.",
    )

    sections = [
        f"# {title}",
        f"## Problem Description\n{problem}",
        f"## Reproduction Steps\n{steps}",
        f"## Expected Behaviour\n{expected}",
        f"## Actual Behaviour\n{actual}",
        f"## Evidence\n{evidence}",
        f"## Uncertainties\n{uncertainties}",
    ]
    return "\n\n".join(sections) + "\n"


def make_download_filename(report_markdown: str) -> str:
    """Build a safe `.md` filename from the report's first `# Title` heading."""
    for line in (report_markdown or "").splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            raw_title = stripped[2:].strip().lower()
            slug = re.sub(r"[^a-z0-9]+", "-", raw_title).strip("-")
            if slug:
                return f"bug-report-{slug[:50].rstrip('-')}.md"
            break
    return "patchpilot-bug-report.md"
