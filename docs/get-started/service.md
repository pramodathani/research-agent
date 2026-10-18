# The service

An agent that trades on its own must keep running when nobody is watching. research-agent runs as the systemd user service `research-agent.service`: systemd starts it at boot, restarts it ten seconds after a crash, and the analysts resume their conversations.

<figure class="diagram">
--8<-- "docs/assets/diagrams/service.svg"
<figcaption>Orange dots are systemd starting the gateway, a crash, and systemd starting it again; blue dots are the analysts' sessions coming back each time. The panel on the right is the going-live checklist that <code>bin/research-agent preflight</code> reports.</figcaption>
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

| Setting in the unit | Why |
|---|---|
| `ExecStart=%h/Projects/research-agent/bin/research-agent serve` | The same command you run by hand |
| `Restart=always`, `RestartSec=10` | A crash costs ten seconds |
| `Environment=PATH=%h/.local/bin:...` | A user service gets a minimal `PATH`; this keeps your tools reachable |
| `TimeoutStopSec=60` | Time for the analysts and Claude Code processes to close |

On 17 October 2026 the gateway was killed with `kill -9`. systemd logged `status=9/KILL`, started a new process eleven seconds later, and the scalper analyst still remembered a word it had been given before the crash.

## Everyday commands

```bash
systemctl --user status research-agent      # running?
journalctl --user -u research-agent -f      # the log, live
systemctl --user restart research-agent     # after changing research_agent.toml
systemctl --user stop research-agent        # stops the analysts; nothing is closed at the broker
```

Stopping the service stops the analysts thinking, but orders and stops already held by UBI stay in place. To close positions, flatten an analyst or fire the kill switch first, as [Going live](../going_live.md#how-to-stop) explains.
