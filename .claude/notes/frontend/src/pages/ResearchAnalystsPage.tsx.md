# ResearchAnalystsPage.tsx

The home page. Each card shows a Research Analyst's state, its models in the order they will be tried, its session, and the last thing it did since the page opened. Routine events such as token use and the end of a turn are skipped when choosing that last thing, because they would hide what the Research Analyst actually did.

Pause and resume take effect at once. The Research Analysts' state is refreshed by the layout every 5 seconds and at once when a turn starts or ends.

Until 2026-10-18 the page also showed the account's balance and each Research Analyst's profit, halts and a Flatten button; they went when the harness stopped trading.

## Creating, retiring and restoring Research Analysts, since 2026-10-18

Each card now shows the Research Analyst's project, cut to three lines with the whole text in the tooltip, and its source, which is a link when it is a web address. The project and source come from `GET /api/research-analyst-records`, which the page reads itself every 30 seconds and again at once when an `research_analyst_created` or `research_analyst_retired` event arrives, because only this page needs them.

The New Research Analyst button opens an inline panel rather than a dialog, in the same style as the Schedule page's new job form, because the form has two long text boxes that are easier to fill on a phone in the page's own scroll than inside a fixed dialog. The name is checked in the browser against the same pattern as the gateway (`RESEARCH_ANALYST_NAME_PATTERN` in `agent_configuration.py`), and the rule is explained in plain words under the Name box, so the most common mistake is caught before a request is sent. Anything else the gateway refuses, such as a name already taken, is shown with the gateway's own `detail` text.

After a successful creation the page waits for both lists to be read again before it selects the new Research Analyst and opens the chat. Selecting it first would let the layout see a chosen Research Analyst missing from its old list and fall back to the first one. The gateway sends the new Research Analyst an introduction message at once, so the user sees it arrive in the chat.

Retire sits behind `ConfirmDialog` without the reason box, because the retire route takes no reason. The dialog says that the Research Analyst stops but its files, memory and study stay and that it can be restored. The button is hidden while only one Research Analyst runs, because the gateway refuses to retire the last one. Retired records are listed under Retired Research Analysts with a Restore button; the section is left out when there are none. The creation time is shown only when the record has one, because the `general` Research Analyst's record predates the field.

States are put into words by `research_analystStateWords`: a sleeping or waiting Research Analyst gets a coloured badge and a muted line explaining what the state means, and the card is highlighted while the Research Analyst is busy or waiting for a turn slot. `research_analyst_sleeping` is skipped when choosing a card's last event, like token use, because it would hide what the Research Analyst last did.
