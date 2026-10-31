"""The website's visitor report, which GoAccess builds from the web server's log, and the private address the gateway serves it at.

The report names visitors' IP addresses, networks and towns, so it is never on the public website. A browser following a link cannot send the gateway's access token, so the address carries a key made from the token instead, as SitePreviews does for study previews.

Typical usage example:

  report = VisitorReport(configuration.website.visitor_report_file, access_token)
  path = report.path()
"""

import datetime
import hashlib
import hmac
from pathlib import Path


class VisitorReport:
    """The visitor report file and its private address.

    Attributes:
        report_file: The HTML report that GoAccess rewrites every few minutes.
    """

    def __init__(self, report_file: Path, access_token: str):
        """Describes the report.

        Args:
            report_file (Path): The HTML report that GoAccess writes.
            access_token (str): The gateway's access token, which the key is made from.
        """
        self.report_file = report_file
        self._secret = access_token.encode('utf-8')

    def key(self) -> str:
        """The key in the report's address.

        Returns:
            str: 32 hexadecimal characters.
        """
        digest = hmac.new(
            self._secret,
            b'website-visitor-report',
            hashlib.sha256,
        ).hexdigest()
        return digest[:32]

    def key_matches(self, key: str) -> bool:
        """Checks a key from an address, in constant time.

        Args:
            key (str): The key in the address.

        Returns:
            bool: True when the key is right.
        """
        return hmac.compare_digest(self.key(), key)

    def path(self) -> str:
        """The report's address on the gateway.

        Returns:
            str: Such as /visitors/<key>/.
        """
        return f'/visitors/{self.key()}/'

    def updated_at(self) -> datetime.datetime | None:
        """When GoAccess last wrote the report.

        Returns:
            datetime.datetime | None: The report's modification time in UTC, or None when there is no report yet.
        """
        if not self.report_file.is_file():
            return None
        return datetime.datetime.fromtimestamp(
            self.report_file.stat().st_mtime, tz=datetime.UTC
        )
