"""Checks a study's hand-off package for trading-agent before the user is asked to install it.

The package is a trading-agent package folder: a package.toml, and one skill per strategy whose SKILL.md explains the strategy and has a section for each thing the plan says trading-agent receives: the monthly target command, suggested risk limits, a capital minimum and the backtest summary. The monthly target command is a script in the skill's scripts/ folder that builds the month's target portfolio; it must not place orders itself, because trading-agent places orders under its own rules.

Each strategy skill also carries a strategy brief in two forms, references/strategy_brief.md and references/strategy_brief.html, which trading-agent's agent reads to turn the study into a trading strategy of its own. The Markdown has a section for each part of the strategy, the HTML is a complete page that loads no scripts from other sites, and SKILL.md points to the brief.

Typical usage example:

  report = HandoffPackageChecker(scanner).check(Path('handoff/jt-momentum'))
  if report.problems:
      ...
"""

import dataclasses
import re
import tomllib
from pathlib import Path

from research_agent.extensions import injection_scanner
from research_agent.publishing import secret_scanner as secret_scanner_module
from research_agent.skills import skill as skill_module

REQUIRED_SECTIONS = (
    'Strategy',
    'Monthly target command',
    'Risk limits',
    'Capital minimum',
    'Backtest summary',
)
BRIEF_FOLDER = 'references'
BRIEF_MARKDOWN = 'strategy_brief.md'
BRIEF_HTML = 'strategy_brief.html'
BRIEF_SECTIONS = (
    'Summary',
    'Universe',
    'Signal',
    'Portfolio construction',
    'Rebalancing',
    'Backtest results',
    'Risks and caveats',
    'Sources',
)
_REMOTE_SCRIPT_PATTERN = re.compile(
    r'<script[^>]*\bsrc\s*=\s*["\']?(?:https?:)?//', re.IGNORECASE
)
_PACKAGE_NAME_PATTERN = re.compile(r'^[a-z0-9][a-z0-9-]{0,63}$')
_ORDER_CALLS = (
    'place_order(',
    'modify_order(',
    'cancel_order(',
    'flatten(',
    'place_bracket_order(',
)
_SCANNED_SUFFIXES = (
    '.md',
    '.py',
    '.toml',
    '.json',
    '.txt',
    '.yaml',
    '.yml',
    '.csv',
    '.html',
)
_INJECTION_SCANNED_SUFFIXES = (
    '.md',
    '.html',
)


@dataclasses.dataclass(frozen=True)
class HandoffReport:
    """The result of checking a hand-off package.

    Attributes:
        folder: The package folder.
        name: The package's name from package.toml, or an empty string.
        skills: The strategy skills it holds, by name.
        files: How many files it holds.
        problems: What must be fixed before it can be installed; empty when it is ready.
    """

    folder: Path
    name: str
    skills: list[str]
    files: int
    problems: list[str]

    def markdown(self) -> str:
        """Describes the package and its problems.

        Returns:
            str: The description in Markdown.
        """
        lines = [
            f'Package **{self.name or "(unnamed)"}** at `{self.folder}`: {len(self.skills)} strategy skills ({", ".join(self.skills) or "none"}), {self.files} files.',
        ]
        if self.problems:
            lines.append('')
            lines.append('Problems to fix first:')
            for problem in self.problems:
                lines.append(f'- {problem}')
        else:
            lines.append(
                'Every required section and strategy brief is present, the target scripts place no orders, and the scans found nothing.'
            )
        return '\n'.join(lines)


class HandoffPackageChecker:
    """Checks hand-off packages."""

    def __init__(self, scanner: secret_scanner_module.SecretScanner):
        """Creates the checker.

        Args:
            scanner (secret_scanner_module.SecretScanner): Looks for secrets in the package's files.
        """
        self._scanner = scanner
        self._injection_scanner = injection_scanner.InjectionScanner()

    def check(self, folder: Path) -> HandoffReport:
        """Checks one package folder.

        Args:
            folder (Path): The package folder.

        Returns:
            HandoffReport: The package's parts and every problem found.
        """
        problems = []
        if not folder.is_dir():
            return HandoffReport(
                folder, '', [], 0, [f'{folder} is not a folder']
            )
        name = self._package_name(folder, problems)
        skills = self._skills(folder, problems)
        files = []
        for path in sorted(folder.rglob('*')):
            if path.is_file() and '__pycache__' not in path.parts:
                files.append(path)
        relative_names = []
        for path in files:
            relative_names.append(str(path.relative_to(folder)))
            if path.suffix in _SCANNED_SUFFIXES:
                text = path.read_text(encoding='utf-8', errors='replace')
                problems.extend(
                    self._scanner.scan_text(text, str(path.relative_to(folder)))
                )
                if path.suffix in _INJECTION_SCANNED_SUFFIXES:
                    for finding in self._injection_scanner.scan(text):
                        problems.append(
                            f'{path.relative_to(folder)} line {finding.line_number} {finding.rule}: "{finding.excerpt}"'
                        )
        problems.extend(self._scanner.scan_file_names(relative_names))
        return HandoffReport(folder, name, skills, len(files), problems)

    def _package_name(self, folder: Path, problems: list[str]) -> str:
        """Reads the package's name from package.toml.

        Args:
            folder (Path): The package folder.
            problems (list[str]): Where problems are added.

        Returns:
            str: The name, or an empty string.
        """
        manifest = folder / 'package.toml'
        if not manifest.is_file():
            problems.append(
                'package.toml is missing; it needs [package] name, description and version'
            )
            return ''
        try:
            data = tomllib.loads(manifest.read_text(encoding='utf-8'))
        except tomllib.TOMLDecodeError as error:
            problems.append(f'package.toml is not valid TOML: {error}')
            return ''
        package = data.get('package', {})
        name = str(package.get('name', ''))
        if not _PACKAGE_NAME_PATTERN.fullmatch(name):
            problems.append(
                f'package.toml [package] name {name!r} must be lower-case letters, digits and hyphens'
            )
        for key in (
            'description',
            'version',
        ):
            if not package.get(key):
                problems.append(f'package.toml [package] has no {key}')
        return name

    def _skills(self, folder: Path, problems: list[str]) -> list[str]:
        """Checks every strategy skill in the package.

        Args:
            folder (Path): The package folder.
            problems (list[str]): Where problems are added.

        Returns:
            list[str]: The skills' names.
        """
        skills_folder = folder / 'skills'
        names = []
        if not skills_folder.is_dir():
            problems.append(
                'skills/ is missing; it needs one folder per strategy with a SKILL.md'
            )
            return names
        for skill_folder in sorted(skills_folder.iterdir()):
            if not skill_folder.is_dir():
                continue
            try:
                parsed = skill_module.SkillParser().parse(
                    skill_folder, 'installed'
                )
            except skill_module.SkillFormatError as error:
                problems.append(str(error))
                continue
            names.append(parsed.name)
            self._check_sections(parsed, problems)
            self._check_scripts(parsed, problems)
            self._check_brief(parsed, problems)
        if not names:
            problems.append('skills/ holds no strategy skill')
        return names

    def _check_sections(
        self, parsed: skill_module.Skill, problems: list[str]
    ) -> None:
        """Checks that the skill has every required section, each with text.

        Args:
            parsed (skill_module.Skill): The skill.
            problems (list[str]): Where problems are added.
        """
        sections = self._sections(parsed.body)
        for required in REQUIRED_SECTIONS:
            text = sections.get(required.lower())
            if text is None:
                problems.append(
                    f'skill {parsed.name} has no "## {required}" section'
                )
            elif len(text.strip()) < 20:
                problems.append(
                    f'skill {parsed.name}\'s "## {required}" section is nearly empty'
                )

    def _check_scripts(
        self, parsed: skill_module.Skill, problems: list[str]
    ) -> None:
        """Checks the monthly target command's scripts.

        Args:
            parsed (skill_module.Skill): The skill.
            problems (list[str]): Where problems are added.
        """
        scripts = sorted((parsed.directory / 'scripts').glob('*.py'))
        if not scripts:
            problems.append(
                f'skill {parsed.name} has no scripts/*.py for its monthly target command'
            )
            return
        command_text = self._sections(parsed.body).get(
            'monthly target command', ''
        )
        mentioned = False
        for script in scripts:
            if script.name in command_text:
                mentioned = True
            source = script.read_text(encoding='utf-8', errors='replace')
            for call in _ORDER_CALLS:
                if call in source:
                    problems.append(
                        f'{script.name} calls {call.rstrip("(")}; the target command must only build the target portfolio, and trading-agent places the orders'
                    )
        if not mentioned:
            problems.append(
                f'skill {parsed.name}\'s "## Monthly target command" section names none of its scripts'
            )

    def _check_brief(
        self, parsed: skill_module.Skill, problems: list[str]
    ) -> None:
        """Checks the strategy brief that trading-agent's agent reads, in Markdown and HTML.

        Args:
            parsed (skill_module.Skill): The skill.
            problems (list[str]): Where problems are added.
        """
        brief_folder = parsed.directory / BRIEF_FOLDER
        markdown_file = brief_folder / BRIEF_MARKDOWN
        html_file = brief_folder / BRIEF_HTML
        markdown_path = f'{BRIEF_FOLDER}/{BRIEF_MARKDOWN}'
        html_path = f'{BRIEF_FOLDER}/{BRIEF_HTML}'
        if markdown_path not in parsed.body:
            problems.append(
                f"skill {parsed.name}'s SKILL.md does not point to {markdown_path}"
            )
        if not markdown_file.is_file():
            problems.append(
                f"skill {parsed.name} has no {markdown_path}, the strategy brief for trading-agent's agent"
            )
        else:
            text = markdown_file.read_text(encoding='utf-8', errors='replace')
            sections = self._sections(text)
            for required in BRIEF_SECTIONS:
                section_text = sections.get(required.lower())
                if section_text is None:
                    problems.append(
                        f'skill {parsed.name}\'s {markdown_path} has no "## {required}" section'
                    )
                elif len(section_text.strip()) < 20:
                    problems.append(
                        f'skill {parsed.name}\'s {markdown_path} "## {required}" section is nearly empty'
                    )
        if not html_file.is_file():
            problems.append(
                f'skill {parsed.name} has no {html_path}, the strategy brief as a web page'
            )
            return
        page = html_file.read_text(encoding='utf-8', errors='replace')
        if not page.lstrip().lower().startswith('<!doctype html'):
            problems.append(
                f"skill {parsed.name}'s {html_path} must be a complete page starting with <!doctype html>"
            )
        if _REMOTE_SCRIPT_PATTERN.search(page):
            problems.append(
                f"skill {parsed.name}'s {html_path} loads a script from another site; put everything the page needs inside it"
            )

    def _sections(self, body: str) -> dict[str, str]:
        """Splits a skill's body into its second-level sections.

        Args:
            body (str): The Markdown after the frontmatter.

        Returns:
            dict[str, str]: Each section's text, keyed by its heading in lower case.
        """
        sections = {}
        current = None
        lines: list[str] = []
        for line in body.splitlines():
            if line.startswith('## '):
                if current is not None:
                    sections[current] = '\n'.join(lines)
                current = line[3:].strip().lower()
                lines = []
            elif current is not None:
                lines.append(line)
        if current is not None:
            sections[current] = '\n'.join(lines)
        return sections
