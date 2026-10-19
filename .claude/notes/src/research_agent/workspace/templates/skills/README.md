# workspace/templates/skills/

The four starter skills are written into workspace/shared/skills/installed/ when that folder does not exist yet, like the starter subagents, so a skill the user deletes stays deleted. They are "installed" skills, which every analyst can read and none can change.

- study-template, companion-site and author-identity come from the research project's memories (research-project-folder-layout, paper-companion-site-format, author-identity) written during the Jegadeesh and Titman study on 2026-10-07. The user's coding conventions are copied into study-template because analysts do not see the user's global Claude Code instructions.
- nse-market-data follows the user's answer to the plan's shared-data question: use UBI through tradingmachine first, and let a project download and store its own data only when it needs more. Its bhavcopy recipe is taken from the J&T study's bhavcopy package.

The injection scanner flagged "Never show the user's own holdings" in companion-site as hiding something from the user, so it was reworded to "leaves out the user's own holdings and account details".

The skills point to the reference study by its public GitHub address, and to brahmagupta and the study's clone by paths under `~`, so they name no user. Once brahmagupta is published, its install line can become a `pip install git+https://github.com/...` address.
