"""Looks for secrets in what a push would publish: the exact secret values the gateway knows, credential shapes, and files that hold credentials.

A finding names what was found and where, never the secret itself, because the findings are shown on an approval card and in the Research Analyst's conversation.

Typical usage example:

  scanner = SecretScanner(redactor)
  findings = scanner.scan_text(added_lines, 'commits to push')
"""

import fnmatch
import re
from collections.abc import Sequence

from research_agent.journal import secret_redactor as secret_redactor_module

_PATTERNS = (
    (
        'a GitHub token',
        re.compile(r'\bgh[pousr]_[A-Za-z0-9]{30,}'),
    ),
    (
        'an Anthropic key',
        re.compile(r'\bsk-ant-[A-Za-z0-9_-]{20,}'),
    ),
    (
        'an API key starting sk-',
        re.compile(r'\bsk-[A-Za-z0-9]{32,}'),
    ),
    (
        'an AWS access key',
        re.compile(r'\bAKIA[0-9A-Z]{16}\b'),
    ),
    (
        'a Google API key',
        re.compile(r'\bAIza[0-9A-Za-z_-]{35}\b'),
    ),
    (
        'a private key',
        re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----'),
    ),
    (
        'a Telegram bot token',
        re.compile(r'\b\d{8,10}:AA[A-Za-z0-9_-]{33}\b'),
    ),
    (
        'the private SSRN dashboard address',
        re.compile(r'hq\.ssrn\.com', re.IGNORECASE),
    ),
    (
        'a password or secret written as a quoted value',
        re.compile(
            r'(?i)\b(password|passwd|secret|api_key|access_token)\s*[:=]\s*["\'][^"\'\s]{8,}["\']'
        ),
    ),
)
_CREDENTIAL_FILE_PATTERNS = (
    '.env',
    '*.env',
    '.env.*',
    '*.pem',
    '*.key',
    'id_rsa*',
    'id_ed25519*',
    '*service-account*.json',
    'credentials*.json',
    '.git-credentials',
    '.netrc',
)
_ALLOWED_FILE_NAMES = ('.env.example',)


class SecretScanner:
    """Finds secrets in text and credential files among file names."""

    def __init__(
        self,
        redactor: secret_redactor_module.SecretRedactor | None = None,
    ):
        """Creates the scanner.

        Args:
            redactor (secret_redactor_module.SecretRedactor | None): Knows the exact secret values of research-agent and tradingmachine, or None to look only for credential shapes.
        """
        self._redactor = redactor

    def scan_text(self, text: str, where: str) -> list[str]:
        """Looks for secrets in a text.

        Args:
            text (str): The text, such as the lines a push would add.
            where (str): What the text is, for the findings.

        Returns:
            list[str]: One finding per kind of secret found, naming the kind and where, never the value.
        """
        findings = []
        if self._redactor is not None and self._redactor.contains_known_secret(
            text
        ):
            findings.append(
                f"one of the gateway's own secret values, in {where}"
            )
        for description, pattern in _PATTERNS:
            if pattern.search(text):
                findings.append(f'{description}, in {where}')
        return findings

    def scan_file_names(self, paths: Sequence[str]) -> list[str]:
        """Looks for files that usually hold credentials.

        Args:
            paths (Sequence[str]): File paths relative to the repository.

        Returns:
            list[str]: One finding per such file.
        """
        findings = []
        for path in paths:
            name = path.rsplit('/', 1)[-1]
            if name in _ALLOWED_FILE_NAMES:
                continue
            for pattern in _CREDENTIAL_FILE_PATTERNS:
                if fnmatch.fnmatch(name, pattern):
                    findings.append(
                        f'{path}, a file that usually holds credentials'
                    )
                    break
        return findings
