# publishing/visitor_report.py

The key is an HMAC of a fixed label with the access token, like the site previews' keys, so the address can be opened from a phone without sending the token, and changing the token changes the address. The report is a single self-contained HTML file from GoAccess, so serving one file is enough.
