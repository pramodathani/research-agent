# publishing/website_templates/

`home.html` and `style.css` are the website's home page. `home.html` is a `string.Template` with `$title`, `$author`, `$description`, `$papers` and `$updated`, chosen over `str.format` so that braces in the HTML need no escaping. Every value except `$papers` is escaped by `PublishedWebsite`, and `$papers` is built from escaped parts.
