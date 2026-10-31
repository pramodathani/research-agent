# publishing/website_templates/

`home.html` and `style.css` are the website's home page. `home.html` is a `string.Template` with `$title`, `$author`, `$description`, `$papers` and `$updated`, chosen over `str.format` so that braces in the HTML need no escaping. Every value except `$papers` is escaped by `PublishedWebsite`, and `$papers` is built from escaped parts.

## Material Design 3 (31 October 2026)

The user asked for the home page to follow Google's style guide. Material Design 3, Google's public design system, was used rather than Google's own brand identity (logo and four-colour palette), so the page cannot be mistaken for one of Google's; the user agreed.

- The colours first came from the Material 3 "fidelity" scheme generated from deep orange #f4511e with the `materialyoucolor` package. The user found the orange unpleasant and asked for the colours Google itself uses, so on the same day they were replaced by the Material 3 colours of Google's own products (Gmail, Drive, Calendar): primary #0b57d0, surfaces #ffffff, #f8fafd and #f0f4f9, text #1f1f1f and #444746, and the matching dark set (primary #a8c7fa on #131314). These values were written from knowledge of Google's products and were not read from a live Google page. The page follows the visitor's device setting for light or dark.
- Cards are filled with the surface-container colour and have no outline, as in Google's products; the top bar is white with a hairline under it.
- The author's profiles (GitHub, LinkedIn, ORCID, SSRN) come from `[[website.profile_links]]` in research_agent.toml and are drawn as outlined Material assist chips. Their links carry `rel="me"`, which lets ORCID and other services that look for it recognise the page as the author's own. Addresses must start with https://, so a typing mistake cannot turn a chip into a javascript: link.
- Text uses Google Sans for headings and Google Sans Text for body text, both served by Google Fonts (checked on 31 October 2026), at Material 3's type scale sizes (display 45/52, headline 24/32, title 22/28, body 16/24, label 14/20 and 12/16).
- Each study is a card with 16px corners, a filled pill button to the paper and a text button to the repository. The top app bar shows the author, so the title is not shown twice.
- The body is a flex column with a minimum height of the window, so the footer stays at the bottom when there are few studies.
