# publishing/published_website.py

Added on 31 October 2026, when the user moved companion sites from GitHub Pages to tradingmachine.co.in.

- Addresses are `/papers/<study>/` rather than subdomains, as the user chose: one certificate, and no DNS change for each new study (the domain has no wildcard record).
- `<study>` is made from the repository's name, so every later version of a study, including each monthly upkeep, lands at the same address without the Research Analyst having to remember a name.
- `stage` copies links as links (`symlinks=True`) and `install` takes the staged copy, so `publish_site` checks exactly the files that go live. Checking the project folder and then copying it would leave a moment in which the Research Analyst, which controls that folder, could swap a file for a link.
- The register, `papers.json`, lives beside `public/` rather than inside it, so it is not served. It records which Research Analyst published each study, for the Projects page's Published page button.
- The home page first used the companion pages' journal typography. On 31 October 2026 the user asked for Google's style on the home page only, so it now follows Material Design 3 (see website_templates/README.md), while each study's own page keeps the journal style. Its footer tells visitors about the server log, because the log keeps IP addresses.
