"""
Static Float Guard Test.
Scans all Python source files in apps/ and config/ to ensure no float()
or FloatField is used in accounting or domain logic.
"""

import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

FORBIDDEN_PATTERNS = [
    (re.compile(r"\bfloat\s*\("), "float(...) function call"),
    (re.compile(r"\bFloatField\b"), "FloatField model or form field"),
]


def test_static_float_guard():
    """
    Fails if any Python file in apps/ or config/ uses float() or FloatField.
    """
    violations = []
    scan_dirs = [BASE_DIR / "apps", BASE_DIR / "config"]

    for scan_dir in scan_dirs:
        for py_file in scan_dir.rglob("*.py"):
            # Skip migrations, __pycache__, and test files
            if "migrations" in py_file.parts or "__pycache__" in py_file.parts:
                continue

            with open(py_file, "r", encoding="utf-8") as f:
                for line_no, line in enumerate(f, start=1):
                    stripped = line.strip()
                    # Skip comment lines
                    if stripped.startswith("#"):
                        continue

                    for pattern, desc in FORBIDDEN_PATTERNS:
                        if pattern.search(stripped):
                            violations.append(
                                f"{py_file.relative_to(BASE_DIR)}:{line_no} contains forbidden {desc}: {stripped}"
                            )

    if violations:
        failure_msg = (
            "Float Guard Violation! Float arithmetic is strictly forbidden:\n"
            + "\n".join(violations)
        )
        assert False, failure_msg

    print(f"Static float guard passed: 0 float usages found across {scan_dirs}.")
