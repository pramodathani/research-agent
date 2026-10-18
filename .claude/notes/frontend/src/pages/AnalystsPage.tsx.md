# AnalystsPage.tsx

The home page. Each card shows an analyst's state, its models in the order they will be tried, its session, and the last thing it did since the page opened. Routine events such as token use and the end of a turn are skipped when choosing that last thing, because they would hide what the analyst actually did.

Pause and resume take effect at once. The analysts' state is refreshed by the layout every 5 seconds and at once when a turn starts or ends.

Until 2026-10-18 the page also showed the account's balance and each analyst's profit, halts and a Flatten button; they went when the harness stopped trading.

## Creating, retiring and restoring analysts, since 2026-10-18

Each card now shows the analyst's project, cut to three lines with the whole text in the tooltip, and its source, which is a link when it is a web address. The project and source come from `GET /api/analyst-records`, which the page reads itself every 30 seconds and again at once when an `analyst_created` or `analyst_retired` event arrives, because only this page needs them.

The New analyst button opens an inline panel rather than a dialog, in the same style as the Schedule page's new job form, because the form has two long text boxes that are easier to fill on a phone in the page's own scroll than inside a fixed dialog. The name is checked in the browser against the same pattern as the gateway (`ANALYST_NAME_PATTERN` in `agent_configuration.py`), and the rule is explained in plain words under the Name box, so the most common mistake is caught before a request is sent. Anything else the gateway refuses, such as a name already taken, is shown with the gateway's own `detail` text.

After a successful creation the page waits for both lists to be read again before it selects the new analyst and opens the chat. Selecting it first would let the layout see a chosen analyst missing from its old list and fall back to the first one. The gateway sends the new analyst an introduction message at once, so the user sees it arrive in the chat.

Retire sits behind `ConfirmDialog` without the reason box, because the retire route takes no reason. The dialog says that the analyst stops but its files, memory and study stay and that it can be restored. The button is hidden while only one analyst runs, because the gateway refuses to retire the last one. Retired records are listed under Retired analysts with a Restore button; the section is left out when there are none. The creation time is shown only when the record has one, because the `general` analyst's record predates the field.

States are put into words by `analystStateWords`: a sleeping or waiting analyst gets a coloured badge and a muted line explaining what the state means, and the card is highlighted while the analyst is busy or waiting for a turn slot. `analyst_sleeping` is skipped when choosing a card's last event, like token use, because it would hide what the analyst last did.
