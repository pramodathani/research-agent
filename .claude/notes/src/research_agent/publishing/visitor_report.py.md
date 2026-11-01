# publishing/visitor_report.py

The key is an HMAC of a fixed label with the access token, like the site previews' keys, so the address can be opened from a phone without sending the token, and changing the token changes the address. The report is a single self-contained HTML file from GoAccess, so serving one file is enough.

`page_file` serves the per-page reports that `deploy/website/report_visitors.sh` writes to `report/pages/<page>.html`. A page name must be lower-case letters, digits and single hyphens, at most 200 characters, which is the shape of a study's folder name under `papers/` and of `home`. Because the name can hold no dot or slash, it cannot climb out of the `pages` folder, and the check needs no path resolution.
