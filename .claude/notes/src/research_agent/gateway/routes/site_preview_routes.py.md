# gateway/routes/site_preview_routes.py

This is the gateway's only route group outside the access-token check besides the webhooks and the web page itself. A wrong key and a missing file both answer 404, and paths are resolved and kept inside the site folder, so the route cannot be used to probe for Research Analysts or read other files. Files are sent with `Cache-Control: no-store` so a rebuilt site is never stale.
