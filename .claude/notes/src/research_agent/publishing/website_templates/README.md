# publishing/website_templates/

`home.html` and `style.css` are the website's home page. `home.html` is a `string.Template` with `$title`, `$author`, `$description`, `$papers` and `$updated`, chosen over `str.format` so that braces in the HTML need no escaping. Every value except `$papers` is escaped by `PublishedWebsite`, and `$papers` is built from escaped parts.

## Material Design 3 (31 October 2026)

The user asked for the home page to follow Google's style guide. Material Design 3, Google's public design system, was used rather than Google's own brand identity (logo and four-colour palette), so the page cannot be mistaken for one of Google's; the user agreed and chose a deep orange accent to match the docs site's Material theme.

- The colours are the Material 3 "fidelity" scheme generated from the seed #f4511e with the `materialyoucolor` package, a port of Google's material-color-utilities. The default "tonal spot" scheme was tried first and turned the seed into a brownish #8c4f3d, so fidelity was chosen to keep the orange. Light and dark schemes both come from the generator, and the page follows the visitor's device setting.
- Text uses Google Sans for headings and Google Sans Text for body text, both served by Google Fonts (checked on 31 October 2026), at Material 3's type scale sizes (display 45/52, headline 24/32, title 22/28, body 16/24, label 14/20 and 12/16).
- Each study is an outlined card with 16px corners, a filled pill button to the paper and a text button to the repository. The top app bar shows the author, so the title is not shown twice.
- The body is a flex column with a minimum height of the window, so the footer stays at the bottom when there are few studies.
