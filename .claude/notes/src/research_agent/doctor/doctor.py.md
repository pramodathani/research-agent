# doctor.py

Each check is its own class in `checks/`, following the user's rule that similar cases get their own self-contained classes rather than one parameterised checker. The doctor builds one backend check per backend in the configuration, choosing the class by the backend's kind.

A check that crashes is reported as failed rather than stopping the report, because the doctor is most needed exactly when something is broken. That is the one deliberate `except Exception` in the project, marked with `# noqa: BLE001`.

The exit status is 1 when any check failed, so the doctor can be used in scripts and before starting the service.

## History

Milestone 21 added `research-agent preflight`, which was the doctor with `going_live=True`: every ordinary check, then the service, Research Analyst loss limits, dry-run order, stock-sharing, Telegram pairing and trading mode checks, and a verdict line saying whether research-agent was ready to trade live.

On 2026-10-18, when trading-agent was turned into research-agent, `preflight`, the `going_live` flag and the verdict were removed, together with the UBI, trading limits, market calendar, Research Analyst loss limits, dry-run order, ownership conflict and trading mode checks. The two going-live checks that still make sense without trading, the Telegram pairing check and the systemd service check, now run in every `doctor` run.

Since 2026-10-18 the doctor is given the Research Analysts' names by the application, which reads them from the Research Analyst store, because research_agent.toml no longer lists them.
