# Going live

This is the plan for the first trading day: finish the checks that only a trading day allows, switch from dry runs to live orders, and watch the first live session. Every step says what to look at and how to stop.

research-agent already runs as the systemd user service `research-agent.service`, in `dry_run` mode. It starts at boot, restarts ten seconds after a crash, and resumes each analyst's conversation.

## Before you start: what live means

In `dry_run` mode, UBI checks every order the analysts place and sends none to a broker. In `live` mode the same orders go to the brokers with real money, and no human approves them. The risk engine's hard limits still apply to every order:

| Limit | Value | From |
|---|---|---|
| Daily loss | 15% of the account; every analyst stops and the account is flattened | TradingRules.md |
| Weekly loss | 35% | TradingRules.md |
| One order's margin | at most 25% of the account | TradingRules.md |
| Option writing | forbidden | TradingRules.md |
| Each analyst's products | intraday and scalper `mis`, positional `cnc` and `nrml`, general any | TradingRules.md |
| Analyst loss limits | the scalper stops for the day at a 3% loss; the other analysts have none | TradingRules.md |
| An analyst flattening itself | waits for your permission, and lapses after 5 minutes | `[approvals]` in research_agent.toml |
| One stock, one analyst | an analyst cannot trade a stock another analyst holds | the risk engine |

Change any of these on the Files page or in `workspace/shared/TradingRules.md` before going live.

## 1. Before the open (by 09:00)

1. Check that everything is in place:

   ```bash
   bin/research-agent preflight
   ```

   Expect one failure, "Dry-run order through UBI", and warnings for the stock-sharing test, Telegram and the trading mode. Anything else that fails must be fixed first; the line says how.

2. Open the web page at <http://127.0.0.1:8140>. The header must say **DRY RUN**, and the dot on the right **Live**.

3. The positional analyst's 08:45 check, the intraday analyst's 09:05 check and the scalper's 09:10 check run by themselves, and from 09:15 the intraday and scalper heartbeats wake them every 10 and 2 minutes. Watch them on the Activity page; each answers on the Chat page of its analyst.

## 2. The trading-day checks, in dry run (09:15 to 10:00)

1. **A dry-run order through UBI.** In Chat, choose the **general** analyst and send:

   > Place a dry-run limit order to buy 1 share of IDEA at the current price, product mis, then tell me what UBI answered.

   The Trading page should show the order under "Analysts' open orders", and general as the owner of IDEA.

2. **Two analysts cannot share a stock.** Choose the **intraday** analyst and send:

   > Try to buy 1 share of IDEA, product mis, as a dry run, and tell me exactly what the risk engine said.

   The risk engine must refuse it with "IDEA belongs to the general analyst; one analyst trades an instrument at a time." The Activity page shows the refusal.

3. **A fill report.** Dry runs reach no broker, so they never fill; the first real fill report is seen in the live session. Ask general to flatten itself afterwards:

   > Flatten your analyst: cancel your open orders and close your positions.

   Because `flatten_analyst` needs your permission, a permission card appears above the message box, and on Telegram if a phone is paired. Press **Allow once** within five minutes. This also checks that permission prompts work before the scalper relies on them at 15:05.

4. Run the check again:

   ```bash
   bin/research-agent preflight
   ```

   It should now end with "Ready to go live", with warnings only for Telegram (if you have not paired a phone) and the trading mode.

## 3. Switch to live

1. In `research_agent.toml`, change the first line to:

   ```toml
   mode = "live"
   ```

2. Restart the service:

   ```bash
   systemctl --user restart research-agent
   ```

3. Reload the web page. The header must now say **LIVE ORDERS** in red.

An analyst that is in the middle of a turn when the service restarts loses that turn; its conversation and everything it had saved are kept.

## 4. Watch the first live session

Keep these pages open:

| Page | What to watch |
|---|---|
| Analysts | Each analyst's state and today's profit or loss |
| Activity | Every order, risk decision and fill as it happens |
| Trading | Positions, which analyst owns each, open orders, halts |
| Models | Claude's five-hour limit, if the analysts talk a lot |

Things that should happen, and what they mean:

- An analyst's **order** event, followed by a **fill** a few seconds later: the broker filled the order, and the analyst is told.
- A **risk engine refused** line: a limit stopped an order. That is the risk engine working, not an error.
- A **model switch** from claude to deepseek: Claude hit a limit or failed, and the analyst carried on with the next model. After a limit, the analyst returns to Claude by itself when the limit resets.
- A **permission request** from the scalper near 15:05: it wants to flatten itself, as its strategy says. Allow it, or it lapses after five minutes.

## How to stop

From gentlest to strongest:

| You want to | Do this | What happens to open positions |
|---|---|---|
| Stop one turn | Stop button in Chat, or `/stop` | Nothing; the analyst just stops thinking |
| Stop one analyst thinking | Pause on the Analysts page, or `/pause intraday` | Nothing; its orders and stops at UBI stay |
| Stop every analyst thinking | `/pause all` on Telegram, or Pause on each analyst card | Nothing |
| Close one analyst's trades | Flatten on the analyst's card | That analyst's orders are cancelled and positions closed |
| Stop everything | The kill switch on the Trading page (type FLATTEN), or `/kill CONFIRM <reason>` on Telegram | Every analyst halts until tomorrow and UBI flattens the whole account |
| Stop research-agent itself | `systemctl --user stop research-agent` | Nothing is closed: orders and bracket stops already at UBI stay in place |

To go back to dry runs at any time, set `mode = "dry_run"` and run `systemctl --user restart research-agent`.

## After the close

At 15:45 each analyst rolls over: it summarises the day, starts a fresh session for tomorrow, and folds its notes into Memory.md. Read the summaries on the Sessions page, and accept or reject any proposals the analysts made on the Files page.

## Useful commands

```bash
systemctl --user status research-agent      # is it running?
journalctl --user -u research-agent -f      # its log, live
systemctl --user restart research-agent     # after changing research_agent.toml
bin/research-agent preflight                # everything, plus the going-live checks
```
