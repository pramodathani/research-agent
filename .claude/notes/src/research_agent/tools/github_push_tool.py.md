# tools/github_push_tool.py

The Research Analyst must name the branch's tip commit, and the gateway pushes exactly that commit, so the card's list of commits is exactly what is sent. Any secret finding refuses the push before the user is asked; the Research Analyst is told to remove the secret from every commit being pushed, because deleting it in a later commit would still publish it. See ../publishing/github_client.py.md and ../publishing/push_preview.py.md.
