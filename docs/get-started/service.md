# The service

A Research Analyst works for hours at a time, often while nobody is watching. research-agent runs as the systemd user service `research-agent.service`: systemd starts it at boot, restarts it ten seconds after a crash, and the Research Analysts resume their conversations.

<figure class="diagram">
--8<-- "docs/assets/diagrams/service.svg"
<figcaption>Orange dots are systemd starting the gateway, a crash, and systemd starting it again; blue dots are the Research Analysts' sessions coming back each time. The panel on the right lists what <code>bin/research-agent doctor</code> checks, including the service itself.</figcaption>
</figure>

## Installing it

The unit file is `deploy/research-agent.service`. Link it into your systemd, then enable and start it:

```bash
systemctl --user link $PWD/deploy/research-agent.service
systemctl --user enable --now research-agent
```

For a user service to run without anyone logged in, lingering must be on for your user, which it is on this machine:

```bash
loginctl show-user $USER -p Linger      # Linger=yes
```

## What it does

The table below explains the main settings in the unit file.

| Setting in the unit | Why |
|---|---|
| `ExecStart=%h/Projects/research-agent/bin/research-agent serve` | The same command you run by hand |
| `Restart=always`, `RestartSec=10` | A crash costs ten seconds |
| `Environment=PATH=%h/.local/bin:...` | A user service gets a minimal `PATH`; this keeps your tools reachable |
| `TimeoutStopSec=60` | Time for the Research Analysts and Claude Code processes to close |

On 17 October 2026, before research-agent was copied from it, trading-agent's gateway was killed with `kill -9`. systemd logged `status=9/KILL`, started a new process eleven seconds later, and a Research Analyst still remembered a word it had been given before the crash. research-agent's unit is the same apart from its name and path.

## Everyday commands

```bash
systemctl --user status research-agent      # running?
journalctl --user -u research-agent -f      # the log, live
systemctl --user restart research-agent     # after changing research_agent.toml
systemctl --user stop research-agent        # stops the gateway and every research_analyst
```

Stopping the service stops the Research Analysts in the middle of whatever they are doing. A turn that was running is lost, but the conversation up to the last finished turn is saved and resumes at the next start. Background commands a Research Analyst started in its sandbox stop with the gateway.
