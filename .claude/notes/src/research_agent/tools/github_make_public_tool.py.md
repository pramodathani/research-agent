# tools/github_make_public_tool.py

Making a repository public publishes every commit on GitHub, so the whole history of origin/<branch> is scanned, not just the latest push. It needs the Publish gate passed (../publishing/stage_requirement.py.md). Other branches on GitHub are not scanned; studies have one branch, and the card says that every branch becomes readable.
