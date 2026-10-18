# publishing/site_previews.py

The plan asked for "site previews in the gateway" so the user can look at a study's page, including from the phone over Tailscale, before publishing. The gateway's API needs the access token in a header, which a browser following a link cannot send, and a site loads its own scripts and data by relative paths. So a preview address carries a key: an HMAC of the analyst's name with the access token. Changing the token invalidates every link. The folder is remembered in the analyst's site_preview.json and served as it is on disk, so a rebuilt site shows on reload.
