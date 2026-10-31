# publishing/github_client.py

## Why the gateway runs gh and git

The plan's safety rule: "GitHub access uses a token kept in the gateway, not in the sandbox. The Research Analyst asks the gateway to push, and the gateway does it only after your approval." On this machine gh is logged in as pramodathani with the token in the desktop keyring (checked 2026-10-18; it also works from a systemd user unit), and git reaches it through `gh auth git-credential`, configured for https://github.com. So the gateway needs no token of its own in .env; it runs gh and git as the user.

## Pushing a named commit

`push_commit` pushes `<commit>:refs/heads/<branch>` rather than the branch, so a Research Analyst that commits again after the approval card was shown cannot slip the new commits into an approved push.

## Homepage instead of Pages

On 31 October 2026 the user moved companion sites from GitHub Pages to their own website, so `pages_url` and `enable_pages` were removed. `set_homepage` keeps the one useful part of `enable_pages`: the repository's homepage, shown beside its description on GitHub, points at the study's page on tradingmachine.co.in. `publish_site` treats a failure here as a warning, because the page is already live by then.

## The Research Paper prefix

On 31 October 2026 the user asked that every study repository start with "Research Paper - ", so that research repositories stand out among their other GitHub repositories. GitHub allows only letters, digits, `.`, `-` and `_` in a repository name and turns spaces into hyphens, so the literal text would become `Research-Paper---<title>`. The user chose `Research-Paper-<Title>` for the name, with the description carrying the literal `Research Paper - ` text.

`study_repository_name` and `study_description` add the prefixes in the gateway rather than relying on the skill alone, because a Research Analyst that forgets would otherwise create a repository the user then has to rename. A prefix already present in another letter case is replaced rather than doubled. The two repositories made before this rule, `jegadeesh-titman-winners-losers-india` and `frazzini-pedersen-betting-against-beta-india`, were left as they were.
