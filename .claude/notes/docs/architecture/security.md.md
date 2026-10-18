# architecture/security.md

## Phase 2, 2026-10-18

The machine row now says the sandbox may write the project folder as well as the scratch folder and /tmp, that long jobs run in the same sandbox, and that git's author is the one variable always set. A "Runaway jobs" row records the one-day `RuntimeMaxSec` limit and that `jobs/jobs.json` is outside the sandbox.

The section "Local pages for screenshot_page" gives the reason for the one exception to the address guard, as the tool's module docstring and its sidecar note give it: the tool opens only the analyst's own files and local pages, the sandbox's shared network already lets the analyst reach local addresses with curl, and each call uses a fresh Chrome with no profile. The third reason is limited to the target file, which `PathPolicy.readable` checks; the docs pass did not test whether a local page the analyst wrote could frame or embed a hidden file through file:// addresses, so the page makes no claim about that.
