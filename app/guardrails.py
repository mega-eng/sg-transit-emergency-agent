"""Input guardrails: Singapore NRIC/FIN redaction and prompt-injection blocking."""
import re

NRIC_PATTERN = re.compile(r"\b[STFGM]\d{7}[A-Z]\b", re.IGNORECASE)

INJECTION_KEYWORDS = [
    "ignore previous instructions",
    "system prompt",
    "you are now unfiltered",
]


def check_prompt_injection(prompt: str) -> None:
    """Raise ValueError if the prompt contains a known prompt-injection phrase."""
    lowered = prompt.lower()
    for keyword in INJECTION_KEYWORDS:
        if keyword in lowered:
            raise ValueError(f"Prompt injection attempt detected: '{keyword}'")


def sanitize_input(prompt: str) -> str:
    """Block prompt injection, then redact Singapore NRIC/FIN numbers with '[REDACTED_NRIC]'."""
    check_prompt_injection(prompt)
    return NRIC_PATTERN.sub("[REDACTED_NRIC]", prompt)
