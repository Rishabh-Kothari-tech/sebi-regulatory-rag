"""Work out which provision a chunk belongs to, for display and citation.

The heading regex labels everything numbered as a regulation. In the source PDF that makes a
paragraph of Schedule III look like "Regulation 7", and a footnote date look like
"Regulation 01". This module keeps the regex and corrects the label from document order:

* after a schedule heading, a numbered paragraph is an item of that schedule;
* a date is not a heading, so the previous provision continues;
* regulation numbers never go down, so a lower number is quoted text in a footnote.

Labels do not affect ranking, because only chunk text is indexed.
"""

import re

from .parsing import HEADING, Section

SCHEDULE_HEADING = re.compile(
    r"(?m)^\s*(?:SCHEDULE\s+([IVXL]+)\b|\d+\[Schedule\s+([IVXL]+)\s*[–:])"
)
AMENDMENT_HISTORY = re.compile(r"(?m)^\s*Note:\s*$")
DATE = re.compile(r"\s*\d{1,2}\.\s*\d{1,2}\.\s*\d{4}")


def _number_key(number: str) -> tuple[int, str]:
    """Sort key that puts 31 < 31A < 31B < 32."""
    digits = re.match(r"\d+", number).group()
    return int(digits), number[len(digits) :]


def provision_labels(text: str, sections: list[Section]) -> list[str]:
    """Return one corrected label per section."""
    schedules = [(m.start(), m[1] or m[2]) for m in SCHEDULE_HEADING.finditer(text)]
    history = [m.start() for m in AMENDMENT_HISTORY.finditer(text)]
    history_start = history[-1] if schedules and history else len(text)

    labels: list[str] = []
    regulation = ""
    for section in sections:
        schedule = next((name for start, name in reversed(schedules) if start <= section.start), "")
        heading = HEADING.match(text, section.start)
        number = heading[1] if heading else None
        is_date = bool(DATE.match(text, section.start))

        if section.start > history_start:
            labels.append("Amendment history")
        elif schedule:
            item = f", item {number}" if number and not is_date else ""
            labels.append(f"Schedule {schedule}{item}")
        elif number:
            goes_down = regulation and _number_key(number) < _number_key(regulation)
            if not is_date and not goes_down:
                regulation = number
            labels.append(f"Regulation {regulation}" if regulation else section.label)
        else:
            labels.append(section.label)
    return labels


def label_span(text: str, provision: str, start: int, end: int) -> str:
    """Add any schedule whose heading falls inside the chunk, after its first line."""
    names = [
        f"Schedule {m[1] or m[2]}"
        for m in SCHEDULE_HEADING.finditer(text, start, end)
        if not provision.startswith(f"Schedule {m[1] or m[2]}")
    ]
    return "; ".join([provision, *names])
