
from __future__ import annotations

import argparse
import html
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path


@dataclass
class TestResults:
    available: bool
    total: int = 0
    passed: int = 0
    failed: int = 0
    skipped: int = 0


def read_junit_report(path: Path) -> TestResults:
    """Read test cases from a JUnit XML report."""
    if not path.is_file():
        print(f"Test report not found: {path}")
        return TestResults(available=False)

    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError) as exc:
        print(f"Could not read test report {path}: {exc}")
        return TestResults(available=False)

    test_cases = list(root.iter("testcase"))

    total = len(test_cases)
    failed = 0
    skipped = 0

    for case in test_cases:
        has_failure = case.find("failure") is not None
        has_error = case.find("error") is not None
        has_skipped = case.find("skipped") is not None

        if has_failure or has_error:
            failed += 1
        elif has_skipped:
            skipped += 1

    passed = total - failed - skipped

    return TestResults(
        available=True,
        total=total,
        passed=passed,
        failed=failed,
        skipped=skipped,
    )


def badge_message(results: TestResults) -> str:
    if not results.available:
        return "report unavailable"

    return (
        f"{results.passed} passed | "
        f"{results.failed} failed | "
        f"{results.skipped} skipped"
    )


def badge_color(results: TestResults) -> str:
    if not results.available:
        return "#9f9f9f"

    if results.failed:
        return "#d73a49"

    return "#2ea44f"


def create_svg_badge(label: str, message: str, color: str) -> str:
    """Create a self-contained SVG badge without external services."""
    label = html.escape(label)
    message = html.escape(message)

    label_width = max(90, len(label) * 7 + 16)
    message_width = max(110, len(message) * 6.5 + 16)
    total_width = label_width + message_width

    return f"""<svg xmlns="http://www.w3.org/2000/svg"
width="{total_width}" height="20" role="img"
aria-label="{label}: {message}">
<title>{label}: {message}</title>
<linearGradient id="b" x2="0" y2="100%">
<stop offset="0" stop-color="#bbb" stop-opacity=".1"/>
<stop offset="1" stop-opacity=".1"/>
</linearGradient>
<clipPath id="r">
<rect width="{total_width}" height="20" rx="3" fill="#fff"/>
</clipPath>
<g clip-path="url(#r)">
<rect width="{label_width}" height="20" fill="#555"/>
<rect x="{label_width}" width="{message_width}" height="20" fill="{color}"/>
<rect width="{total_width}" height="20" fill="url(#b)"/>
</g>
<g fill="#fff" text-anchor="middle"
font-family="Verdana,Geneva,DejaVu Sans,sans-serif"
font-size="11">
<text x="{label_width / 2}" y="14">{label}</text>
<text x="{label_width + message_width / 2}" y="14">{message}</text>
</g>
</svg>
"""


def write_badge(
    output_dir: Path,
    filename: str,
    label: str,
    results: TestResults,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    svg = create_svg_badge(
        label=label,
        message=badge_message(results),
        color=badge_color(results),
    )

    (output_dir / filename).write_text(svg, encoding="utf-8")


def combine_results(
    backend: TestResults,
    frontend: TestResults,
) -> TestResults:
    if not backend.available or not frontend.available:
        return TestResults(available=False)

    total = backend.total + frontend.total
    passed = backend.passed + frontend.passed
    failed = backend.failed + frontend.failed
    skipped = backend.skipped + frontend.skipped

    return TestResults(
        available=True,
        total=total,
        passed=passed,
        failed=failed,
        skipped=skipped,
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate SVG badges from backend and frontend JUnit reports."
    )
    parser.add_argument("--backend", type=Path, required=True)
    parser.add_argument("--frontend", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    backend = read_junit_report(args.backend)
    frontend = read_junit_report(args.frontend)
    combined = combine_results(backend, frontend)

    write_badge(
        args.output,
        "backend-tests.svg",
        "Backend tests",
        backend,
    )
    write_badge(
        args.output,
        "frontend-tests.svg",
        "Frontend tests",
        frontend,
    )
    write_badge(
        args.output,
        "total-tests.svg",
        "Automated tests",
        combined,
    )

    print("Generated test badges:")
    print(f"Backend:  {badge_message(backend)}")
    print(f"Frontend: {badge_message(frontend)}")
    print(f"Combined: {badge_message(combined)}")

    # Missing reports produce unavailable badges rather than stale green ones.
    return 0


if __name__ == "__main__":
    sys.exit(main())
