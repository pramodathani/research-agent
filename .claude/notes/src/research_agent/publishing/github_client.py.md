# publishing/github_client.py

## Why the gateway runs gh and git

The plan's safety rule: "GitHub access uses a token kept in the gateway, not in the sandbox. The analyst asks the gateway to push, and the gateway does it only after your approval." On this machine gh is logged in as pramodathani with the token in the desktop keyring (checked 2026-10-18; it also works from a systemd user unit), and git reaches it through `gh auth git-credential`, configured for https://github.com. So the gateway needs no token of its own in .env; it runs gh and git as the user.

## Pushing a named commit

`push_commit` pushes `<commit>:refs/heads/<branch>` rather than the branch, so an analyst that commits again after the approval card was shown cannot slip the new commits into an approved push.

## Pages address

`pages_url` lower-cases the owner, because GitHub Pages addresses are lower case (pramodathani.github.io).
