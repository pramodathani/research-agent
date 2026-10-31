# tools/publish_site_tool.py

Replaces github_enable_pages, removed on 31 October 2026 when the user moved companion sites to their own website. The user chose to keep making study repositories public at the Publish gate, so the tool requires a public repository, as Pages did.

- Text files are scanned with the same SecretScanner as pushes; binary files, such as pictures, are only checked by name.
- The 100 MB and 5,000-file limits are far above the companion-site skill's guidance of a snapshot under about 1 MB, and are there to stop an accidental copy of a data folder.
- On 31 October 2026 the domain led to the router's login page from this machine, until the user switched on the router's NAT loopback the same day; since then the live address can be checked from here.
