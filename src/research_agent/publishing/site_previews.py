"""Which folder holds each analyst's study site, and the private address the gateway serves it at.

A browser following a link cannot send the gateway's access token, so a preview's address carries a key instead: an HMAC of the analyst's name made with the access token. Only someone who has the token, or was given the link, can open it, and changing the token changes every key.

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
    """The site previews of every analyst."""

    def __init__(
        self,
        layout: workspace_layout.WorkspaceLayout,
        access_token: str,
    ):
        """Creates the previews.

        Args:
            layout (workspace_layout.WorkspaceLayout): Where each analyst's folder is.
            access_token (str): The gateway's access token, which the keys are made from.
        """
        self._layout = layout
        self._secret = access_token.encode('utf-8')

    def key(self, analyst_name: str) -> str:
        """The key in an analyst's preview address.

        Args:
            analyst_name (str): The analyst.

        Returns:
            str: 32 hexadecimal characters.
        """
        digest = hmac.new(
            self._secret,
            f'site-preview:{analyst_name}'.encode(),
            hashlib.sha256,
        ).hexdigest()
        return digest[:32]

    def key_matches(self, analyst_name: str, key: str) -> bool:
        """Checks a key from an address, in constant time.

        Args:
            analyst_name (str): The analyst named in the address.
            key (str): The key in the address.

        Returns:
            bool: True when the key is the analyst's.
        """
        return hmac.compare_digest(self.key(analyst_name), key)

    def path(self, analyst_name: str) -> str:
        """The preview's address on the gateway.

        Args:
            analyst_name (str): The analyst.

        Returns:
            str: Such as /preview/momentum/<key>/.
        """
        return f'/preview/{analyst_name}/{self.key(analyst_name)}/'

    def set_folder(self, analyst_name: str, folder: Path) -> None:
        """Remembers the folder an analyst's preview serves.

        Args:
            analyst_name (str): The analyst.
            folder (Path): The site folder, inside the analyst's project.
        """
        settings = self._settings_file(analyst_name)
        settings.write_text(
            json.dumps(
                {
                    'folder': str(folder),
                }
            ),
            encoding='utf-8',
        )

    def folder(self, analyst_name: str) -> Path | None:
        """The folder an analyst's preview serves.

        Args:
            analyst_name (str): The analyst.

        Returns:
            Path | None: The folder, or None when the analyst has not set one or it no longer exists.
        """
        settings = self._settings_file(analyst_name)
        if not settings.is_file():
            return None
        folder = Path(
            json.loads(settings.read_text(encoding='utf-8'))['folder']
        )
        if not folder.is_dir():
            return None
        return folder

    def _settings_file(self, analyst_name: str) -> Path:
        """Where an analyst's preview folder is remembered.

        Args:
            analyst_name (str): The analyst.

        Returns:
            Path: The file.
        """
        return self._layout.analyst_directory(analyst_name) / SETTINGS_FILE_NAME
