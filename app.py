"""PatchPilot — Dark, soft-curved premium two-column Streamlit interface."""

import os
from urllib.parse import quote
from dotenv import load_dotenv
import streamlit as st

from ai_client import BugReportGenerationError, generate_bug_report
from image_utils import (
    ALLOWED_EXTENSIONS,
    MAX_FILE_SIZE_MB,
    validate_bug_description,
    validate_screenshot,
)
from report_formatter import format_bug_report_markdown, make_download_filename

# Load variables from a local .env file if one exists (keeps API keys out of code).
load_dotenv()


def _build_doodle_background_uri() -> str:
    """Return a subtle, tileable SVG doodle pattern encoded as a CSS data URI."""
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="420" height="420" viewBox="0 0 420 420" fill="none" stroke-linecap="round" stroke-linejoin="round">
      <!-- Cute bug doodle -->
      <g stroke="rgba(148,163,184,0.11)" stroke-width="1.6" transform="translate(48,46) rotate(-14)">
        <ellipse cx="18" cy="22" rx="11" ry="14"/>
        <path d="M9 17h18M18 17v19M12 8l-4-5M24 8l4-5M7 18l-6-2M7 24l-6 1M7 29l-5 4M29 18l6-2M29 24l6 1M29 29l5 4"/>
      </g>
      <!-- Code brackets doodle -->
      <path d="M188 54l-11 11 11 11M212 54l11 11-11 11M203 50l-6 30" stroke="rgba(129,140,248,0.14)" stroke-width="1.6"/>
      <!-- Magnifying glass doodle -->
      <g stroke="rgba(148,163,184,0.11)" stroke-width="1.6" transform="translate(320,52)">
        <circle cx="16" cy="16" r="12"/>
        <path d="M25 25l11 11M12 12c2-2 5-2 7 0"/>
      </g>
      <!-- Soft squiggly wave -->
      <path d="M40 165c14-14 26 14 40 0s26 14 40 0" stroke="rgba(56,189,248,0.11)" stroke-width="1.6"/>
      <!-- Patch / Band-aid doodle -->
      <g stroke="rgba(129,140,248,0.13)" stroke-width="1.6" transform="translate(238,165) rotate(24)">
        <rect x="0" y="0" width="40" height="18" rx="9"/>
        <path d="M14 2v14M26 2v14"/>
        <circle cx="19" cy="7" r="1" fill="rgba(129,140,248,0.16)"/>
        <circle cx="22" cy="11" r="1" fill="rgba(129,140,248,0.16)"/>
      </g>
      <!-- Loopy dashed arrow -->
      <path d="M330 225c-18-8-28 14-12 24 14 9 28-6 18-18-12-12-30 10-44 26" stroke="rgba(148,163,184,0.10)" stroke-width="1.5" stroke-dasharray="4 5"/>
      <path d="M291 251l1 7 7-1" stroke="rgba(148,163,184,0.10)" stroke-width="1.5"/>
      <!-- Checklist / note card doodle -->
      <g stroke="rgba(148,163,184,0.10)" stroke-width="1.5" transform="translate(68,285) rotate(-8)">
        <rect x="0" y="0" width="38" height="44" rx="8"/>
        <path d="M10 14h18M10 23h14M10 32h10"/>
      </g>
      <!-- Sparkles and tiny dots -->
      <path d="M190 292l3 8 8 3-8 3-3 8-3-8-8-3 8-3z" stroke="rgba(129,140,248,0.15)" stroke-width="1.3"/>
      <path d="M362 338l2 6 6 2-6 2-2 6-2-6-6-2 6-2z" stroke="rgba(56,189,248,0.14)" stroke-width="1.3"/>
      <path d="M142 128l6 6M148 128l-6 6" stroke="rgba(148,163,184,0.11)" stroke-width="1.5"/>
      <circle cx="295" cy="118" r="2.2" stroke="rgba(148,163,184,0.12)" stroke-width="1.4"/>
      <circle cx="152" cy="366" r="2.5" stroke="rgba(129,140,248,0.14)" stroke-width="1.4"/>
      <path d="M250 365c10-10 20 8 32-2" stroke="rgba(148,163,184,0.10)" stroke-width="1.5"/>
    </svg>"""
    return f"data:image/svg+xml,{quote(svg)}"


def _build_custom_css() -> str:
    """Return the custom CSS block including the subtle doodle background."""
    doodle_uri = _build_doodle_background_uri()
    return f"""
<style>
    .stApp {{
        background-color: #0B1120;
        background-image:
            url("{doodle_uri}"),
            radial-gradient(circle at 15% 0%, rgba(99, 102, 241, 0.16) 0%, transparent 42%),
            radial-gradient(circle at 85% 10%, rgba(56, 189, 248, 0.10) 0%, transparent 38%);
        background-repeat: repeat, no-repeat, no-repeat;
        background-size: 420px 420px, auto, auto;
    }}
</style>
"""


_COMPONENT_CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500&family=Plus+Jakarta+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@600;700&display=swap');

    .stApp,
    .stMarkdown p,
    .stMarkdown li,
    .pp-brand-subtitle,
    .pp-empty-state,
    label,
    input,
    textarea,
    button {
        font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif !important;
    }
    .pp-brand-title,
    h1, h2, h3, h4,
    [data-testid="stHeadingWithActionElements"] h1,
    [data-testid="stHeadingWithActionElements"] h2,
    [data-testid="stHeadingWithActionElements"] h3,
    .stMarkdown h1,
    .stMarkdown h2,
    .stMarkdown h3 {
        font-family: 'Space Grotesk', 'Segoe UI', sans-serif !important;
        letter-spacing: -0.02em;
    }
    code, pre {
        font-family: 'JetBrains Mono', Consolas, monospace !important;
    }
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2.75rem;
        max-width: 1220px;
    }
    .pp-header {
        background:
            radial-gradient(circle at 0% 50%, rgba(59, 130, 246, 0.22) 0%, transparent 45%),
            radial-gradient(circle at 100% 50%, rgba(56, 189, 248, 0.16) 0%, transparent 45%),
            linear-gradient(135deg, rgba(16, 31, 61, 0.90) 0%, rgba(12, 23, 46, 0.95) 100%);
        border: 1px solid rgba(96, 165, 250, 0.26);
        border-radius: 24px;
        padding: 1.4rem 1.75rem;
        margin-bottom: 1.5rem;
        box-shadow: 0 14px 36px rgba(29, 78, 216, 0.18);
        backdrop-filter: blur(12px);
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 1rem;
        flex-wrap: wrap;
    }
    .pp-brand-title {
        font-size: 1.85rem;
        font-weight: 700;
        color: #F8FAFC;
        margin: 0;
        line-height: 1.2;
    }
    .pp-brand-subtitle {
        font-size: 0.95rem;
        color: #93C5FD;
        margin: 0.3rem 0 0 0;
    }
    .pp-badge {
        display: inline-block;
        padding: 0.4rem 0.9rem;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 600;
        letter-spacing: 0.01em;
    }
    .pp-badge-ok {
        background: rgba(59, 130, 246, 0.20);
        color: #DBEAFE;
        border: 1px solid rgba(96, 165, 250, 0.42);
    }
    .pp-badge-warn {
        background: rgba(245, 158, 11, 0.16);
        color: #FDE68A;
        border: 1px solid rgba(251, 191, 36, 0.35);
    }
    .pp-empty-state {
        background:
            radial-gradient(circle at 85% 15%, rgba(56, 189, 248, 0.18) 0%, transparent 55%),
            radial-gradient(circle at 15% 85%, rgba(59, 130, 246, 0.16) 0%, transparent 55%),
            rgba(11, 25, 52, 0.78);
        border: 1.5px dashed rgba(96, 165, 250, 0.34);
        border-radius: 18px;
        padding: 1.65rem;
        color: #CBD5E1;
        font-size: 0.94rem;
        line-height: 1.7;
    }
    .pp-empty-state code {
        background: rgba(59, 130, 246, 0.22);
        color: #BFDBFE;
        padding: 0.15rem 0.45rem;
        border-radius: 8px;
    }
    [data-testid="stVerticalBlockBorderWrapper"] {
        background:
            radial-gradient(circle at 12% 8%, rgba(59, 130, 246, 0.24) 0%, transparent 52%),
            radial-gradient(circle at 88% 92%, rgba(56, 189, 248, 0.16) 0%, transparent 55%),
            linear-gradient(160deg, rgba(15, 29, 58, 0.90) 0%, rgba(11, 22, 44, 0.95) 100%);
        border-radius: 24px !important;
        border: 1px solid rgba(96, 165, 250, 0.28) !important;
        box-shadow: 0 16px 42px rgba(29, 78, 216, 0.20), inset 0 1px 0 rgba(147, 197, 253, 0.12);
        padding: 0.4rem;
    }
    [data-testid="stFileUploaderDropzone"] {
        border-radius: 18px !important;
        border: 1.5px dashed rgba(96, 165, 250, 0.36) !important;
        background:
            radial-gradient(circle at 50% 0%, rgba(59, 130, 246, 0.16) 0%, transparent 70%),
            rgba(13, 27, 56, 0.78) !important;
    }
    [data-baseweb="textarea"],
    [data-baseweb="base-input"],
    textarea {
        border-radius: 16px !important;
        border-color: rgba(96, 165, 250, 0.26) !important;
        background:
            radial-gradient(circle at 10% 0%, rgba(59, 130, 246, 0.14) 0%, transparent 65%),
            rgba(12, 25, 52, 0.85) !important;
    }
    [data-baseweb="tab-panel"] {
        background:
            radial-gradient(circle at 90% 10%, rgba(56, 189, 248, 0.14) 0%, transparent 55%),
            radial-gradient(circle at 10% 90%, rgba(59, 130, 246, 0.16) 0%, transparent 55%),
            rgba(10, 22, 46, 0.74);
        border: 1px solid rgba(96, 165, 250, 0.22);
        border-radius: 18px;
        padding: 1.1rem 1.25rem;
        margin-top: 0.5rem;
    }
    [data-testid="stImage"] img {
        border-radius: 16px;
        border: 1px solid rgba(96, 165, 250, 0.24);
    }
    button[kind="primary"],
    [data-testid="stDownloadButton"] button[kind="primary"] {
        background: linear-gradient(135deg, #2563EB 0%, #38BDF8 100%) !important;
        border: none !important;
        border-radius: 14px !important;
        font-weight: 600 !important;
        box-shadow: 0 6px 20px rgba(37, 99, 235, 0.36);
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }
    button[kind="primary"]:hover,
    [data-testid="stDownloadButton"] button[kind="primary"]:hover {
        transform: translateY(-1px);
        box-shadow: 0 8px 24px rgba(56, 189, 248, 0.44);
    }
    button[kind="secondary"] {
        border-radius: 14px !important;
        border-color: rgba(96, 165, 250, 0.28) !important;
        background: rgba(17, 34, 68, 0.7) !important;
    }
    [data-baseweb="tab-list"] {
        background: rgba(11, 24, 50, 0.8);
        border-radius: 14px;
        padding: 4px;
        gap: 6px;
        border: 1px solid rgba(96, 165, 250, 0.18);
    }
    [data-baseweb="tab"] {
        border-radius: 10px !important;
        padding: 0.4rem 0.9rem !important;
    }
    [data-testid="stAlert"] {
        border-radius: 16px !important;
    }
</style>
"""


def _build_full_css() -> str:
    """Combine the background doodle CSS with component styling."""
    return _build_custom_css() + _COMPONENT_CSS


def _init_session_state() -> None:
    """Initialize session state keys used to keep the editable report across reruns."""
    if "has_report" not in st.session_state:
        st.session_state["has_report"] = False
    if "report_editor" not in st.session_state:
        st.session_state["report_editor"] = ""
    if "last_ai_draft" not in st.session_state:
        st.session_state["last_ai_draft"] = ""


def _reset_report_to_draft() -> None:
    """Restore the editor text back to the latest AI-generated draft."""
    st.session_state["report_editor"] = st.session_state.get("last_ai_draft", "")


def _render_header(api_key_present: bool) -> None:
    """Render the top SaaS-style header bar with API configuration status."""
    badge_class = "pp-badge pp-badge-ok" if api_key_present else "pp-badge pp-badge-warn"
    badge_text = "Gemini API Ready" if api_key_present else "API Key Setup Needed"
    st.markdown(
        f"""
        <div class="pp-header">
            <div>
                <div class="pp-brand-title">🩹 PatchPilot</div>
                <div class="pp-brand-subtitle">
                    Convert screenshots and short notes into structured, evidence-backed bug reports
                </div>
            </div>
            <span class="{badge_class}">{badge_text}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not api_key_present:
        st.warning(
            "GEMINI_API_KEY was not found. Copy `.env.example` to `.env`, paste your "
            "Gemini API key, save the file, and reload this page."
        )


def _render_input_panel() -> None:
    """Render the left-column bug evidence upload and description card."""
    with st.container(border=True):
        st.subheader("1. Bug Input")
        st.caption("Upload a screenshot and briefly describe what went wrong.")

        uploaded_file = st.file_uploader(
            "Screenshot",
            type=list(ALLOWED_EXTENSIONS),
            help=f"Accepted formats: PNG, JPG, JPEG, WEBP (max {MAX_FILE_SIZE_MB} MB).",
        )
        st.caption(
            "Privacy tip: avoid uploading screenshots with passwords, API keys, or personal data."
        )

        validated_image = None
        screenshot_error = None
        if uploaded_file is not None:
            validated_image, screenshot_error = validate_screenshot(uploaded_file)
            if screenshot_error:
                st.error(screenshot_error)
            elif validated_image is not None:
                width, height = validated_image.size
                st.image(
                    validated_image,
                    caption=f"{uploaded_file.name} ({width}×{height}px)",
                    width="stretch",
                )

        description = st.text_area(
            "Bug Description",
            placeholder=(
                "Example: Clicking 'Save Profile' shows a red error banner, "
                "even though all required fields are filled in."
            ),
            height=135,
        )

        if st.button("Generate Bug Report", type="primary", width="stretch"):
            if uploaded_file is None:
                screenshot_error = "Please upload a screenshot before generating a report."

            cleaned_description, description_error = validate_bug_description(description)

            if screenshot_error:
                st.error(screenshot_error)
            if description_error:
                st.error(description_error)

            if (
                not screenshot_error
                and not description_error
                and validated_image is not None
                and cleaned_description is not None
            ):
                with st.spinner("Analyzing screenshot and drafting bug report..."):
                    try:
                        report_data = generate_bug_report(
                            image=validated_image,
                            bug_description=cleaned_description,
                            screenshot_filename=uploaded_file.name,
                        )
                        report_markdown = format_bug_report_markdown(
                            report=report_data,
                            screenshot_filename=uploaded_file.name,
                        )
                    except BugReportGenerationError as exc:
                        st.error(str(exc))
                    else:
                        st.session_state["last_ai_draft"] = report_markdown
                        st.session_state["report_editor"] = report_markdown
                        st.session_state["has_report"] = True
                        st.success("Report ready! Review, edit, or download on the right.")


def _render_report_panel() -> None:
    """Render the right-column report preview, Markdown editor, and download card."""
    with st.container(border=True):
        st.subheader("2. Structured Bug Report")

        if not st.session_state.get("has_report"):
            st.caption("Your AI-generated report will appear here.")
            st.markdown(
                """
                <div class="pp-empty-state">
                    <strong>How it works:</strong>
                    <ol style="margin: 0.5rem 0 0.75rem 1.25rem; padding: 0;">
                        <li>Upload a UI screenshot and add a short description on the left.</li>
                        <li>Click <strong>Generate Bug Report</strong> to analyze visible evidence.</li>
                        <li>Review, edit Markdown if needed, and download your <code>.md</code> file.</li>
                    </ol>
                    <strong>Included sections:</strong> Title, Problem Description, Reproduction Steps,
                    Expected Behaviour, Actual Behaviour, Evidence, and Uncertainties.
                </div>
                """,
                unsafe_allow_html=True,
            )
            return

        st.caption(
            "Review every section—especially Uncertainties—before sharing or downloading."
        )

        tab_preview, tab_edit = st.tabs(["Preview", "Edit Markdown"])
        current_markdown = st.session_state.get("report_editor", "")

        with tab_preview:
            if current_markdown.strip():
                st.markdown(current_markdown)
            else:
                st.info("The report is currently empty. Add text in Edit Markdown to preview it.")

        with tab_edit:
            st.text_area(
                "Edit Markdown",
                key="report_editor",
                height=440,
                label_visibility="collapsed",
            )

        current_markdown = st.session_state.get("report_editor", "")
        is_empty = not current_markdown.strip()
        if is_empty:
            st.warning("Report text cannot be empty when downloading.")

        col_download, col_reset = st.columns([2, 1])
        with col_download:
            st.download_button(
                label="Download Report (.md)",
                data=current_markdown,
                file_name=make_download_filename(current_markdown),
                mime="text/markdown",
                type="primary",
                disabled=is_empty,
                width="stretch",
            )
        with col_reset:
            st.button(
                "Reset Draft",
                on_click=_reset_report_to_draft,
                disabled=current_markdown == st.session_state.get("last_ai_draft", ""),
                width="stretch",
            )


def main() -> None:
    """Render the PatchPilot two-column workspace."""
    st.set_page_config(
        page_title="PatchPilot",
        page_icon="🩹",
        layout="wide",
    )
    st.markdown(_build_full_css(), unsafe_allow_html=True)
    _init_session_state()

    api_key_present = bool(os.getenv("GEMINI_API_KEY"))
    _render_header(api_key_present)

    left_col, right_col = st.columns([5, 7], gap="large")
    with left_col:
        _render_input_panel()
    with right_col:
        _render_report_panel()


if __name__ == "__main__":
    main()
