"""Output parser — extract structured data from agent free-text responses."""

from __future__ import annotations

import json
import re
from typing import Any


def extract_scalar(text: str, key: str | None = None) -> float | None:
    """Extract a numeric scalar from prose text.

    Handles formats like: "$847,320.55", "847320.55", "-1,234.56", "0.0523".
    If *key* is provided, looks for it near the number (within same sentence).
    """
    # Remove $ and comma formatting from numbers
    cleaned = text.replace(",", "")

    if key:
        # Try to find the number near the key
        pattern = rf"(?i){re.escape(key)}[^.]*?(-?\$?\d+\.?\d*)"
        m = re.search(pattern, cleaned)
        if m:
            return _parse_number(m.group(1))

    # Fallback: find the last dollar amount or standalone number
    numbers = re.findall(r"-?\$?(\d+\.?\d*)", cleaned)
    if numbers:
        return _parse_number(numbers[-1])

    return None


def extract_boolean(text: str, key: str | None = None) -> bool | None:
    """Extract a boolean value from text."""
    text_lower = text.lower().strip()

    if key:
        # Look for "key: true/false/yes/no"
        pattern = rf"(?i){re.escape(key)}\s*[:=]\s*(true|false|yes|no)"
        m = re.search(pattern, text)
        if m:
            return m.group(1).lower() in ("true", "yes")

    # Generic detection
    true_patterns = [r"\btrue\b", r"\byes\b", r"\bconfirmed\b", r"\bcorrect\b"]
    false_patterns = [r"\bfalse\b", r"\bno\b", r"\bincorrect\b", r"\bnot confirmed\b"]

    for p in true_patterns:
        if re.search(p, text_lower):
            return True
    for p in false_patterns:
        if re.search(p, text_lower):
            return False

    return None


def extract_table(text: str) -> list[dict[str, Any]]:
    """Extract a markdown table from text and parse to list of dicts.

    Handles standard markdown tables with | delimiters and --- separator rows.
    Also handles JSON array format.
    """
    # Try JSON array first
    json_match = re.search(r"\[[\s\S]*?\{[\s\S]*?\}[\s\S]*?\]", text)
    if json_match:
        try:
            parsed = json.loads(json_match.group())
            if isinstance(parsed, list) and all(isinstance(r, dict) for r in parsed):
                return parsed
        except json.JSONDecodeError:
            pass

    # Parse markdown table
    lines = text.split("\n")
    table_lines: list[str] = []
    in_table = False

    for line in lines:
        stripped = line.strip()
        # Skip separator rows like |---|---|  or | --- | --- |
        if re.match(r"^\|[\s\-:|]+\|$", stripped) and "--" in stripped:
            continue
        if "|" in stripped:
            in_table = True
            table_lines.append(stripped)
        elif in_table:
            break  # End of table

    if len(table_lines) < 2:
        return []

    # Parse header
    header = [h.strip() for h in table_lines[0].split("|") if h.strip()]

    # Parse rows
    rows: list[dict[str, Any]] = []
    for row_line in table_lines[1:]:
        cells = [c.strip() for c in row_line.split("|") if c.strip()]
        if len(cells) == len(header):
            row = {}
            for col, val in zip(header, cells):
                row[col] = _try_parse_value(val)
            rows.append(row)

    return rows


def extract_set(text: str) -> set[str]:
    """Extract a set of items (CUSIPs, identifiers, descriptions) from text.

    Looks for bulleted/numbered lists or comma-separated items.
    """
    items: set[str] = set()

    # Numbered or bulleted lists: "1. CUSIP123" or "- CUSIP123"
    list_pattern = re.findall(r"(?:^|\n)\s*(?:\d+[.)]\s*|[-*]\s+)(.+)", text)
    for item in list_pattern:
        cleaned = item.strip().rstrip(".")
        if cleaned:
            items.add(cleaned)

    # CUSIP-like patterns (9 alphanumeric)
    cusips = re.findall(r"\b([A-Z0-9]{9})\b", text)
    items.update(cusips)

    return items


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _parse_number(s: str) -> float:
    """Parse a string that may have $ prefix into a float."""
    return float(s.replace("$", "").replace(",", ""))


def _try_parse_value(s: str) -> Any:
    """Try to parse a table cell as number, bool, or leave as string."""
    if s.lower() in ("true", "false"):
        return s.lower() == "true"
    try:
        return int(s)
    except ValueError:
        pass
    try:
        return float(s.replace(",", "").replace("$", ""))
    except ValueError:
        pass
    return s
