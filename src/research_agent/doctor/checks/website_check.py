"""Checks that the user's own website answers over HTTPS with a valid certificate, and that its visitor report is current.

The check connects to the web server's home network address and names the domain in the TLS handshake, as a visitor's browser would.

Typical usage example:

  result = WebsiteCheck(configuration.website).run()
"""

import datetime

import httpx

from research_agent.configuration import agent_configuration
from research_agent.doctor import doctor_check
from research_agent.publishing import visitor_report

_TIMEOUT_SECONDS = 10.0
_REPORT_STALE_AFTER = datetime.timedelta(minutes=30)


class WebsiteCheck(doctor_check.DoctorCheck):
    """Checks the website and its visitor report."""

    name = 'Website'

    def __init__(
        self,
        website_configuration: agent_configuration.WebsiteConfiguration,
    ):
        """Creates the check.

        Args:
            website_configuration (agent_configuration.WebsiteConfiguration): The domain, the web server's address and the state folder.
        """
        self._configuration = website_configuration

    def run(self) -> doctor_check.CheckResult:
        """Fetches the home page and looks at the visitor report's age.

        Returns:
            doctor_check.CheckResult: OK when the page answers and the report is under 30 minutes old, a warning when only the report is missing or old, and failed when the page does not answer.
        """
        domain = self._configuration.domain
        try:
            with httpx.Client(timeout=_TIMEOUT_SECONDS) as client:
                response = client.get(
                    f'https://{self._configuration.local_address}/',
                    headers={
                        'Host': domain,
                    },
                    extensions={
                        'sni_hostname': domain,
                    },
                )
            response.raise_for_status()
        except httpx.HTTPError as error:
            return doctor_check.CheckResult(
                doctor_check.CheckStatus.FAILED,
                f'https://{domain}/ did not answer at {self._configuration.local_address} ({error!r}); start it with: docker compose up -d website website_visitors website_locations',
            )
        report = visitor_report.VisitorReport(
            self._configuration.visitor_report_file, ''
        )
        updated = report.updated_at()
        if updated is None:
            return doctor_check.CheckResult(
                doctor_check.CheckStatus.WARNING,
                f'https://{domain}/ answers, but there is no visitor report yet at {report.report_file}.',
            )
        age = datetime.datetime.now(datetime.UTC) - updated
        if age > _REPORT_STALE_AFTER:
            return doctor_check.CheckResult(
                doctor_check.CheckStatus.WARNING,
                f'https://{domain}/ answers, but the visitor report is {int(age.total_seconds() // 60)} minutes old; check: docker compose logs website_visitors',
            )
        return doctor_check.CheckResult(
            doctor_check.CheckStatus.OK,
            f'https://{domain}/ answers with a valid certificate, and the visitor report is {int(age.total_seconds() // 60)} minutes old.',
        )
