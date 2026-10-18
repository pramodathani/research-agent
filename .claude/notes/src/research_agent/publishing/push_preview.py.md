# publishing/push_preview.py

Every line added by the commits being pushed is scanned, not just the files at the tip, because a secret committed and then deleted is still published by the commit that added it. The same reasoning makes github_make_public scan the whole history on GitHub before a repository becomes public.
