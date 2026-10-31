# Memory

A Research Analyst remembers at four time scales. The table below lists them from the shortest to the longest.

| Layer | Kept in | Lasts |
|---|---|---|
| The conversation | The model's context, and the session log | Until it is compressed, or the day ends |
| The session | `sessions/<day>-<number>.jsonl`, one per day | Searchable for ever |
| Notes | `notes/<day>.md`, one to three lessons after a turn | Folded into Memory.md at the rollover |
| Memory.md | The Research Analyst's lasting lessons, read at every turn | Until the Research Analyst or you change it |

<figure class="diagram">
--8<-- "docs/assets/diagrams/memory.svg"
<figcaption>The session keeper resumes or rolls over the Research Analyst's session before each turn; the memory tools write the Research Analyst's own files, and every write is checkpointed first. The blue dots are what comes back from the session store and the journal.</figcaption>
</figure>

## Restarts and the daily rollover

When the gateway starts, each Research Analyst resumes the session it saved. At 23:30 every day, and at the first turn of a new day if the gateway was down, the Research Analyst summarises the day, folds its notes into Memory.md, and starts a fresh session whose first message carries the summary. The summaries are on the Sessions page.

## Searching the past

`search_sessions` lets a Research Analyst ask its own past, such as "which source did I use for NSE delisted shares last time?". It searches earlier exchanges, daily summaries, notes, and the journal of tool calls and results. The Sessions page offers the same search.

## Checkpoints

A snapshot of the Research Analyst's own files (Memory.md, memory/, notes/ and its own skills) is taken before every change, by the Research Analyst, the curator or you, in a git repository of its own at `workspace/.checkpoints/<research_analyst>.git`. Restoring one snapshots the current files first, so a restore can itself be undone. Your own files are not part of it.

## Context compression

A model's context window is finite. Past 70% of it, before the next turn, the Research Analyst first gets a silent turn to save what matters to its memory, and then the older part of the conversation is replaced by a summary. Past 85% in the middle of a long turn, the conversation is compressed at once, without the flush.

<figure class="diagram">
--8<-- "docs/assets/diagrams/compression.svg"
<figcaption>Compression for Qwen and Gemma: the memory-flush turn writes to the Research Analyst's own files, the conversation is summarised, and the turn runs on the fresh conversation. Claude does the same through Claude Code's own compaction, with a flush first.</figcaption>
</figure>

On 17 October 2026, in trading-agent, from which research-agent was copied, Qwen kept three numbers it had been given through a compression, and Claude kept a stated preference through `/compact`.
