# ResearchAnalystMenu.tsx

The header's Research Analyst chooser, styled like Claude Code's menus, with arrow-key navigation and Enter to choose.

Since 2026-10-18 each row's state comes from `research_analystStateWords`: the dot is orange while the Research Analyst is busy or waiting for a turn slot and blue while it sleeps, and the full explanation is in the state's tooltip. The menu uses the short words, because a long phrase such as "waiting for a turn" wrapped the Research Analyst's name in the narrow list.
