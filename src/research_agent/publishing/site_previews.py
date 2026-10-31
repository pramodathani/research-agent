"""Which folder holds each Research Analyst's study site, and the private address the gateway serves it at.

A browser following a link cannot send the gateway's access token, so a preview's address carries a key instead: an HMAC of the Research Analyst's name made with the access token. Only someone who has the token, or was given the link, can open it, and changing the token changes every key.

Typical usage example:

  previews = SitePreviews(layout, access_token)
  previews.set_folder('momentum', site_folder)
  path = previews.path('momentum')
"""

import hashlib
import hmac
import json
from pathlib import Path

from research_agent.workspace import workspace_layout

SETTINGS_FILE_NAME = 'site_preview.json'


class SitePreviews:
    """The site previews of every Research Analyst."""

    def __init__(
        self,
        layout: workspace_layout.WorkspaceLayout,
        access_token: str,
    ):
        """Creates the previews.

        Args:
            layout (workspace_layout.WorkspaceLayout): Where each Research Analyst's folder is.
            access_token (str): The gateway's access token, which the keys are made from.
        """
        self._layout = layout
        self._secret = access_token.encode('utf-8')

    def key(self, research_analyst_name: str) -> str:
        """The key in a Research Analyst's preview address.

        Args:
            research_analyst_name (str): The Research Analyst.

        Returns:
            str: 32 hexadecimal characters.
        """
        digest = hmac.new(
            self._secret,
            f'site-preview:{research_analyst_name}'.encode(),
            hashlib.sha256,
        ).hexdigest()
        return digest[:32]

    def key_matches(self, research_analyst_name: str, key: str) -> bool:
        """Checks a key from an address, in constant time.

        Args:
            research_analyst_name (str): The Research Analyst named in the address.
            key (str): The key in the address.

        Returns:
            bool: True when the key is the Research Analyst's.
        """
        return hmac.compare_digest(self.key(research_analyst_name), key)

    def path(self, research_analyst_name: str) -> str:
        """The preview's address on the gateway.

        Args:
            research_analyst_name (str): The Research Analyst.

        Returns:
            str: Such as /preview/momentum/<key>/.
        """
        return f'/preview/{research_analyst_name}/{self.key(research_analyst_name)}/'

    def set_folder(self, research_analyst_name: str, folder: Path) -> None:
        """Remembers the folder a Research Analyst's preview serves.

        Args:
            research_analyst_name (str): The Research Analyst.
            folder (Path): The site folder, inside the Research Analyst's project.
        """
        settings = self._settings_file(research_analyst_name)
        settings.write_text(
            json.dumps(
                {
                    'folder': str(folder),
                }
            ),
            encoding='utf-8',
        )

    def folder(self, research_analyst_name: str) -> Path | None:
        """The folder a Research Analyst's preview serves.

        Args:
            research_analyst_name (str): The Research Analyst.

        Returns:
            Path | None: The folder, or None when the Research Analyst has not set one or it no longer exists.
        """
        settings = self._settings_file(research_analyst_name)
        if not settings.is_file():
            return None
        folder = Path(
            json.loads(settings.read_text(encoding='utf-8'))['folder']
        )
        if not folder.is_dir():
            return None
        return folder

    def _settings_file(self, research_analyst_name: str) -> Path:
        """Where a Research Analyst's preview folder is remembered.

        Args:
            research_analyst_name (str): The Research Analyst.

        Returns:
            Path: The file.
        """
        return (
            self._layout.research_analyst_directory(research_analyst_name)
            / SETTINGS_FILE_NAME
        )
