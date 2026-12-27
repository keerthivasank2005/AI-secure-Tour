"""Logging filter that redacts tokens, emails, phones, and precise coordinates."""

import logging
import re

_PATTERNS = (
    # Bearer JWT tokens
    (re.compile(r"Bearer\s+[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+"), "Bearer [REDACTED]"),
    # Email addresses
    (re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"), "[EMAIL_REDACTED]"),
    # Precise coordinates like lat=13.06123 or "latitude": 13.061234
    (
        re.compile(r'(["\']?(?:lat|lon|lng|latitude|longitude)["\']?\s*[:=]\s*)-?\d{1,3}\.\d{3,}', re.I),
        r"\1[COORD_REDACTED]",
    ),
    # Phone numbers (10-15 digits with optional + and separators)
    (re.compile(r"(?<!\d)\+?\d[\d\s\-]{8,14}\d(?!\d)"), "[PHONE_REDACTED]"),
)


def scrub_pii(text: str) -> str:
    result = text
    for pattern, replacement in _PATTERNS:
        result = pattern.sub(replacement, result)
    return result


class PIIScrubbingFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        try:
            rendered = record.getMessage()
            scrubbed = scrub_pii(rendered)
            if scrubbed != rendered:
                record.msg = scrubbed
                record.args = ()
        except Exception:
            # Never break logging
            pass
        return True
