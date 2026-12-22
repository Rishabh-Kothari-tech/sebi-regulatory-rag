"""Find regulation and schedule headings with a regular expression.

This is a heuristic. It matches any line that starts like "30. (1)" or "SCHEDULE III", so it
also matches numbered items inside schedules and footnote dates such as "01.04.2016".
"""

import re
from dataclasses import dataclass

HEADING = re.compile(r"(?m)^\s*(?:(\d{1,3}[A-Z]{0,2})\.\s*(?=\(?\d|[A-Z])|(SCHEDULE\s+[IVXL]+)\b)")


@dataclass(frozen=True)
class Section:
    """A span of the source text, from one heading to the next."""

    label: str
    start: int
    end: int


def find_sections(text: str) -> list[Section]:
    """Split the text at each heading. Text before the first heading is not returned."""
    matches = list(HEADING.finditer(text))
    if not matches:
        return [Section("Unclassified", 0, len(text))]

    sections = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        number, schedule = match.groups()
        label = f"Regulation {number}" if number else schedule.title()
        sections.append(Section(label, match.start(), end))
    return sections
