"""Unit tests for PatchPilot core modules (uses mocked AI client, no network calls)."""

import io
import unittest
from types import SimpleNamespace
from PIL import Image
from google.genai import errors

from ai_client import (
    BugReportGenerationError,
    generate_bug_report,
    get_configured_api_key,
)
from image_utils import (
    MAX_FILE_SIZE_BYTES,
    prepare_image_for_ai,
    validate_bug_description,
    validate_screenshot,
)
from prompts import SYSTEM_PROMPT, build_user_prompt
from report_formatter import (
    BugReportData,
    format_bug_report_markdown,
    make_download_filename,
)


def _make_image_bytes(size=(100, 80), fmt="PNG") -> io.BytesIO:
    buf = io.BytesIO()
    Image.new("RGB", size, color="white").save(buf, format=fmt)
    buf.seek(0)
    return buf


class ImageAndTextValidationTests(unittest.TestCase):
    def test_validate_screenshot_rejects_missing_or_empty(self):
        img, err = validate_screenshot(None)
        self.assertIsNone(img)
        self.assertIsNotNone(err)

        img, err = validate_screenshot(io.BytesIO(b""))
        self.assertIsNone(img)
        self.assertIn("empty", err.lower())

    def test_validate_screenshot_rejects_corrupt_and_unsupported_format(self):
        img, err = validate_screenshot(io.BytesIO(b"not-an-image"))
        self.assertIsNone(img)
        self.assertIsNotNone(err)

        gif_buf = _make_image_bytes(fmt="GIF")
        img, err = validate_screenshot(gif_buf)
        self.assertIsNone(img)
        self.assertIn("unsupported", err.lower())

    def test_validate_screenshot_rejects_oversized_file(self):
        class OversizedUpload:
            def getvalue(self):
                return b"x" * (MAX_FILE_SIZE_BYTES + 1)

        img, err = validate_screenshot(OversizedUpload())
        self.assertIsNone(img)
        self.assertIn("too large", err.lower())

    def test_validate_screenshot_accepts_valid_png_and_jpeg(self):
        for fmt in ("PNG", "JPEG"):
            img, err = validate_screenshot(_make_image_bytes(size=(240, 120), fmt=fmt))
            self.assertIsNone(err)
            self.assertIsNotNone(img)
            self.assertEqual(img.size, (240, 120))

    def test_prepare_image_for_ai_resizes_large_images(self):
        large = Image.new("RGB", (3200, 1600), color="white")
        raw_bytes, mime = prepare_image_for_ai(large, max_dimension=1600)
        self.assertEqual(mime, "image/png")
        resized = Image.open(io.BytesIO(raw_bytes))
        self.assertLessEqual(max(resized.size), 1600)

    def test_validate_bug_description(self):
        cleaned, err = validate_bug_description("   ")
        self.assertIsNone(cleaned)
        self.assertIsNotNone(err)

        cleaned, err = validate_bug_description("hi")
        self.assertIsNone(cleaned)
        self.assertIn("at least", err.lower())

        cleaned, err = validate_bug_description("  Submit button freezes  ")
        self.assertIsNone(err)
        self.assertEqual(cleaned, "Submit button freezes")


class PromptAndFormatterTests(unittest.TestCase):
    def test_prompts_include_accuracy_rules_and_user_context(self):
        self.assertIn("uncertainties", SYSTEM_PROMPT.lower())
        self.assertIn("no invented reproduction steps", SYSTEM_PROMPT.lower())

        prompt = build_user_prompt("Checkout throws 500", "checkout.png")
        self.assertIn("checkout.png", prompt)
        self.assertIn("Checkout throws 500", prompt)

    def test_format_bug_report_markdown_has_all_seven_sections(self):
        report = BugReportData(
            title="Login fails with invalid session",
            problem_description="User sees a red alert banner when clicking Sign In.",
            reproduction_steps=["Open Login page", "Click Sign In"],
            expected_behaviour="User should be signed in.",
            actual_behaviour="Red banner displays 'Invalid session'.",
            evidence=["Banner text reads 'Invalid session'."],
            uncertainties=["Server logs and browser console errors are not visible."],
        )
        md = format_bug_report_markdown(report, screenshot_filename="login.png")
        for heading in (
            "# Login fails with invalid session",
            "## Problem Description",
            "## Reproduction Steps",
            "## Expected Behaviour",
            "## Actual Behaviour",
            "## Evidence",
            "## Uncertainties",
        ):
            self.assertIn(heading, md)
        self.assertIn("Uploaded screenshot: `login.png`", md)

    def test_format_bug_report_markdown_uses_fallbacks_when_empty(self):
        empty_report = BugReportData(
            title="",
            problem_description="",
            reproduction_steps=[],
            expected_behaviour="",
            actual_behaviour="",
            evidence=[],
            uncertainties=[],
        )
        md = format_bug_report_markdown(empty_report)
        self.assertIn("# Untitled Bug Report", md)
        self.assertIn("Reproduction steps were not provided", md)
        self.assertIn("Not explicitly stated by the reporter", md)

    def test_make_download_filename(self):
        self.assertEqual(
            make_download_filename("# Login Fails! (500)"),
            "bug-report-login-fails-500.md",
        )
        self.assertEqual(make_download_filename(""), "patchpilot-bug-report.md")


class AIClientTests(unittest.TestCase):
    def test_get_configured_api_key_rejects_missing_and_placeholder(self):
        for bad in ("", "   ", "your_gemini_api_key_here"):
            with self.assertRaises(BugReportGenerationError):
                get_configured_api_key(bad)

    def test_generate_bug_report_with_mock_client(self):
        expected = BugReportData(
            title="Profile save error",
            problem_description="Saving profile displays an error banner.",
            reproduction_steps=["Click Save Profile"],
            expected_behaviour="Profile saves successfully.",
            actual_behaviour="Error banner appears.",
            evidence=["Red error banner is shown."],
            uncertainties=["Underlying API response code is unknown."],
        )

        class FakeModels:
            def generate_content(self, **kwargs):
                return SimpleNamespace(parsed=expected, text=expected.model_dump_json())

        fake_client = SimpleNamespace(models=FakeModels())
        result = generate_bug_report(
            image=Image.new("RGB", (100, 100), color="white"),
            bug_description="Clicking Save Profile shows an error.",
            screenshot_filename="profile.png",
            api_key="test-key",
            client=fake_client,
        )
        self.assertEqual(result.title, expected.title)

    def test_generate_bug_report_translates_api_errors(self):
        for code, expected_phrase in (
            (401, "authentication failed"),
            (404, "not found"),
            (429, "rate limit"),
            (503, "server error"),
        ):
            class FailingModels:
                def __init__(self, status_code: int):
                    self.status_code = status_code

                def generate_content(self, **kwargs):
                    raise errors.APIError(
                        self.status_code,
                        {"error": {"message": "test error"}},
                    )

            fake_client = SimpleNamespace(models=FailingModels(code))
            with self.assertRaises(BugReportGenerationError) as ctx:
                generate_bug_report(
                    image=Image.new("RGB", (50, 50)),
                    bug_description="Button does nothing",
                    api_key="test-key",
                    client=fake_client,
                )
            self.assertIn(expected_phrase, str(ctx.exception).lower())


if __name__ == "__main__":
    unittest.main()
