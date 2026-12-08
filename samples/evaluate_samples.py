"""Generate sample UI screenshots and evaluate PatchPilot across test cases."""

import json
from pathlib import Path
from dotenv import load_dotenv
from PIL import Image, ImageDraw

import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ai_client import generate_bug_report
from image_utils import validate_bug_description, validate_screenshot
from report_formatter import format_bug_report_markdown

SAMPLES_DIR = Path(__file__).resolve().parent
SCREENSHOTS_DIR = SAMPLES_DIR / "screenshots"
REPORTS_DIR = SAMPLES_DIR / "reports"
REQUIRED_HEADINGS = (
    "# ",
    "## Problem Description",
    "## Reproduction Steps",
    "## Expected Behaviour",
    "## Actual Behaviour",
    "## Evidence",
    "## Uncertainties",
)


def create_sample_screenshots() -> None:
    """Create simple synthetic UI screenshots for reproducible sample testing."""
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)

    # Case 1: Login error banner
    img1 = Image.new("RGB", (640, 360), color="#f8fafc")
    d1 = ImageDraw.Draw(img1)
    d1.rectangle([120, 40, 520, 310], fill="#ffffff", outline="#cbd5e1", width=2)
    d1.text((150, 60), "Sign In - Demo App", fill="#0f172a")
    d1.rectangle([150, 95, 490, 130], fill="#fee2e2", outline="#ef4444", width=1)
    d1.text((162, 107), "Error: Invalid session token (401)", fill="#b91c1c")
    d1.rectangle([150, 150, 490, 180], fill="#f1f5f9", outline="#94a3b8")
    d1.text((160, 160), "user@example.com", fill="#334155")
    d1.rectangle([150, 195, 490, 225], fill="#f1f5f9", outline="#94a3b8")
    d1.text((160, 205), "********", fill="#334155")
    d1.rectangle([150, 245, 270, 280], fill="#2563eb")
    d1.text((185, 257), "Sign In", fill="#ffffff")
    img1.save(SCREENSHOTS_DIR / "case_1_login_error.png")

    # Case 2: Checkout HTTP 500
    img2 = Image.new("RGB", (640, 360), color="#ffffff")
    d2 = ImageDraw.Draw(img2)
    d2.rectangle([0, 0, 640, 48], fill="#1e293b")
    d2.text((24, 18), "ShopDemo / Checkout", fill="#ffffff")
    d2.rectangle([80, 90, 560, 260], fill="#fef2f2", outline="#dc2626", width=2)
    d2.text((105, 120), "HTTP 500 - Internal Server Error", fill="#991b1b")
    d2.text((105, 155), "Payment request could not be completed.", fill="#7f1d1d")
    d2.text((105, 195), "Total: $49.00", fill="#1e293b")
    img2.save(SCREENSHOTS_DIR / "case_2_checkout_500.png")

    # Case 3: Layout overlap on buttons
    img3 = Image.new("RGB", (640, 360), color="#f8fafc")
    d3 = ImageDraw.Draw(img3)
    d3.rectangle([80, 50, 560, 290], fill="#ffffff", outline="#cbd5e1", width=2)
    d3.text((110, 80), "Profile Settings", fill="#0f172a")
    d3.text((110, 125), "Display Name: Alex", fill="#334155")
    d3.rectangle([110, 210, 230, 245], fill="#e2e8f0", outline="#64748b")
    d3.text((145, 222), "Cancel", fill="#0f172a")
    d3.rectangle([165, 215, 305, 250], fill="#16a34a")
    d3.text((185, 227), "Save Changes", fill="#ffffff")
    img3.save(SCREENSHOTS_DIR / "case_3_layout_overlap.png")

    # Case 4: Minimal / ambiguous screen
    img4 = Image.new("RGB", (640, 360), color="#ffffff")
    d4 = ImageDraw.Draw(img4)
    d4.rectangle([40, 40, 600, 320], outline="#94a3b8", width=2)
    d4.text((70, 80), "Dashboard", fill="#0f172a")
    d4.text((70, 120), "Status: Loading...", fill="#64748b")
    img4.save(SCREENSHOTS_DIR / "case_4_missing_context.png")


def evaluate() -> int:
    """Run all sample test cases and verify structured report generation."""
    load_dotenv(ROOT_DIR / ".env")
    create_sample_screenshots()
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    cases = json.loads((SAMPLES_DIR / "test_cases.json").read_text(encoding="utf-8"))
    passed = 0

    for case in cases:
        case_id = case["id"]
        image_path = SAMPLES_DIR / case["screenshot"]
        description = case["description"]

        with image_path.open("rb") as fh:
            image, img_err = validate_screenshot(fh)
        cleaned_desc, desc_err = validate_bug_description(description)

        if img_err or desc_err or image is None or cleaned_desc is None:
            print(f"[FAIL] {case_id}: validation failed ({img_err or desc_err})")
            continue

        report_data = generate_bug_report(
            image=image,
            bug_description=cleaned_desc,
            screenshot_filename=image_path.name,
        )
        markdown = format_bug_report_markdown(
            report=report_data,
            screenshot_filename=image_path.name,
        )

        missing = [h for h in REQUIRED_HEADINGS if h not in markdown]
        report_file = REPORTS_DIR / f"{case_id}.md"
        report_file.write_text(markdown, encoding="utf-8")

        if missing:
            print(f"[FAIL] {case_id}: missing sections {missing}")
        else:
            passed += 1
            print(f"[PASS] {case_id} -> {report_file.relative_to(ROOT_DIR)}")

    total = len(cases)
    rate = (passed / total * 100) if total else 0.0
    print(f"Evaluation summary: {passed}/{total} passed ({rate:.0f}%)")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(evaluate())
