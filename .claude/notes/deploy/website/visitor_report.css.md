# deploy/website/visitor_report.css

This stylesheet restyles the GoAccess visitor report in Google's Material Design 3 style, using the "Google Workspace" flavour from `~/Downloads/google-material-design-guide.md`: Google Sans and Google Sans Text, the blue GM3 palette, a tinted page background with white rounded panels, pill buttons and Material Symbols icons. The home page already follows the same guide.

## How it reaches the page

GoAccess writes one self-contained HTML file, and the gateway serves only that file (`/visitors/{key}/`), so a separate stylesheet linked with `--html-custom-css` would need a second route. Instead, `report_visitors.sh` copies this file into a `<style>` element just before `</head>` each time it rebuilds the report. The file is mounted read-only into the `website_visitors` container at `/visitor_report.css`.

The container bind-mounts the single file. Some editors replace a file instead of rewriting it, which leaves the container looking at the old copy, so run `docker compose restart website_visitors` after editing it.

## Why so many `!important` rules

GoAccess ships Bootstrap 3 and its own theme rules, and its dark themes use selectors such as `.dark.gray .grid-module`, which are more specific than anything here. Colour, background and border rules therefore use `!important`, and most rules also name the `html.dark` form, so the page keeps its Material colours even if a reader once picked a GoAccess dark theme, which GoAccess remembers in the browser's local storage.

## Light and dark mode

The page follows the reader's system setting through `prefers-color-scheme`, with the light and dark token values from section 18 of the guide. GoAccess's own theme picker is hidden (the first heading and list in the settings panel), and `report_visitors.sh` passes `--html-prefs` with the `bright` theme, so GoAccess does not add its dark classes by default; its default would otherwise be `darkGray`.

## Icons

GoAccess draws icons with an embedded Font Awesome 4 subset called `fa`. Each `.fa-*::before` rule here replaces the Font Awesome character with a Material Symbols ligature name, and `.fa` switches the font to Material Symbols Outlined. Every icon GoAccess uses in version 1.9.3 is mapped; the list came from its templates and from the `getIcon` switch in its script. A new GoAccess version that adds an icon would show a blank square for it until a mapping is added. The browsers panel uses `public` instead of a Chrome logo, because the guide forbids product logos.

## Layout details

- GoAccess wraps its content in `.container-fluid` with a 75px left margin, for the collapsed side navigation; the margin is 64px here to match the 48px icon buttons.
- The summary tiles come in two `.row` elements of six. Each row becomes a CSS grid, and `.wrap-general-items` stacks the two rows with an 8px gap. On phones the grid is fixed at two columns.
- The "Dashboard" heading is hidden on wide screens, and the report's own title (`Visitors to tradingmachine.co.in`) becomes the page heading instead. On phones the heading keeps its menu icon, which opens the panel list.
- The tile colours map GoAccess's colour classes onto tonal containers: black to secondary, green to tertiary, red to error, blue to primary and gray to surface container.
- The two chart series use the guide's first two chart colours: blue `#0B57D0` for hits and orange `#E8710A` for visitors, with lighter versions in dark mode.

## The page chips

`.report-pages` is the row of filter chips that `report_visitors.sh` adds under the title: "All pages", "Home page" and one per study, with the current report ticked in `secondary-container`, as the guide's selected filter chip. The row has `order: 3` and a full-width basis so it wraps onto its own line in the flex page header. The chips are `inline-block`, not flex, because `text-overflow: ellipsis` only works on a block that holds the text directly; a long label then ends in an ellipsis instead of being clipped.

## The world map

The geolocation map's country colours are set inline by GoAccess's script, from each country's visitor count. An `!important` fill here would beat those inline colours and paint every country the same, which happened in the first version, so the stylesheet sets only the country outlines and leaves the fill to GoAccess.

## Fonts

The fonts come from Google Fonts through `@import`. The report is opened only over Tailscale by the owner, so the font requests reveal nothing about the site's visitors. If Google Fonts cannot be reached, the text falls back to Roboto or Arial, and the icons show their ligature names as words.
