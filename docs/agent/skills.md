# Skills

A **skill** is a written procedure in the open `SKILL.md` format, with optional scripts and reference files beside it. Only each skill's name and one-line description are in an analyst's instructions; when a task matches, the analyst loads the whole skill with `load_skill` and follows it. You can also ask for one directly with `/<skill-name>`.

<figure class="diagram">
--8<-- "docs/assets/diagrams/skills.svg"
<figcaption>Your installed skills and the analyst's own skills are offered to each turn. Each use is recorded; the curator patches, merges and archives the analyst's own skills, and the skill writer takes a checkpoint before every change.</figcaption>
</figure>

## Two homes

Skills live in two places, and the table below says who may change each.

| Skills | Where | Who changes them |
|---|---|---|
| Yours | `workspace/shared/skills/installed/`, and the `skills/` folder of each package | Only you, with `bin/research-agent skills import <folder, zip or git URL>` |
| The analyst's own | `workspace/analysts/<analyst>/skills/agent/` | The analyst, with `skill_create`, `skill_patch` and `skill_archive` |

A skill can say which programs and environment variables it needs. When one is missing, the skill is hidden from the analyst, and the Skills page lists it as hidden with what it lacks.

## Skills the analyst writes

After a multi-step task it will need again, an analyst is nudged to write the procedure down as a skill. Each use is recorded with whether a tool failed afterwards or the turn ended in an error. At the daily rollover, the curator looks at the analyst's own skills: it patches the ones that keep going wrong, merges duplicates, and archives skills not used for 30 days. A checkpoint is taken before each change, so any of them can be undone.

On 17 October 2026, in trading-agent, from which research-agent was copied, Claude wrote a `range-check` skill from one run, and Qwen then followed it on another stock through `/range-check`. A research analyst would write skills such as the steps for downloading and adjusting NSE bhavcopy files.
