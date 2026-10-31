---
name: companion-site
description: How to build a study's companion web page, the static, paper-styled interactive page the user chose for every study, published on the user's own website, https://tradingmachine.co.in, after approval. Use it at the Companion site stage.
---

# Companion site

Every study gets a companion web page: a static page that reads like a research paper and lets a reader explore every variant of the study. The user described the first one built this way as "perfect", so build each new page to the same design, described in full below.

## What the page is

- **It is a static page.** It is not Streamlit and has no server of its own. It is served from the user's own website, at `https://tradingmachine.co.in/papers/<study>/`, where `<study>` is the repository's name without `Research-Paper-`, in lower case. The website's home page lists every published study.
- **Its links are relative**, such as `data/snapshot.json` and `style.css`, never starting with `/`, because the page lives in a sub-folder of the website.
- **Its `<head>` has a `<title>` and a `<meta name="description">`.** The home page lists the study by its title, with the description, one or two sentences, underneath. `publish_site` refuses a page without a title.
- **It shows every variant the study has.** It leaves out the user's own holdings and account details.
- **It reads like a research paper**, with these parts in order:
  1. a centred title and the author block from the author-identity skill;
  2. an abstract with keywords and JEL codes;
  3. a suggested-citation box with a Copy button;
  4. numbered sections, with "Figure n." and "Table n." captions;
  5. a Declarations section before the References: conflicts of interest ("may hold positions… not investment advice"), data and code availability, and funding (none);
  6. the References, then a small footnote.
- **Tables** look like a journal's, with horizontal rules only: 2px at the top and bottom, 1px under the header, and no vertical lines. Numbers are right-aligned with a fixed number of decimals, and a t-statistic sits in brackets under its estimate.
- **Typography:** Times New Roman, falling back to Tinos from Google Fonts and then Liberation Serif. Share symbols use JetBrains Mono. The text column is 760px wide, with 17px body text and justified paragraphs.
- **Controls** sit in a sticky, boxed "specification" panel near the top, with one control per choice the study varies, such as the ranking period, the holding period, the universe, and before or after costs.
- **The page is light only.** Write no `prefers-color-scheme: dark` block. If the user reports a dark page, it is probably a cached stylesheet from an old version: ask them to hard-refresh with Ctrl+Shift+R before changing anything.
- **It works on a phone.** At 400px wide the column fills the screen, wide tables scroll sideways inside their own box, and the specification panel stops being sticky.

## The files

```
src/<package>/
├── site/
│   ├── index.html          the paper's text, the specification panel, and empty containers for tables and charts
│   ├── style.css           the typography, tables and panel above
│   ├── app.js              reads the snapshot, follows the URL hash, fills tables and draws charts
│   └── data/               the JSON snapshot, written by build_snapshot
├── <topic>/site_snapshot.py    one class that turns the study's results into the snapshot
├── scripts/build_snapshot.py   the program that writes site/data/
└── site_server.py              serves site/ locally for the console script
```

- **`index.html`** holds all the prose, so the page reads well even before the data loads. Tables and charts are empty elements with ids, such as `<table id="table-headline">`, that `app.js` fills.
- **`app.js`** is plain JavaScript with no build step. It fetches the JSON files once, reads the current choice from the URL hash, and redraws every table and chart that depends on it when a control changes. Keep the state in the hash, such as `#j12-k3-skip5-top500`, so every view can be linked, and update the hash when a control changes.
- **The snapshot** in `site/data/` is compact JSON written from derived results only, never raw exchange data. Store the smallest building blocks, such as monthly returns of each variant rather than holdings, and compute views in the browser. The backtesting engine's `PerformanceReport.to_dict()` and `result.json` give curves, drawdowns and a monthly grid ready to use. Every summary number uses the same common sample as the README. Keep the whole snapshot under about 1 MB.
- **`site_server.py`** holds a `SiteServerApplication` class whose `main` class method serves the installed `site/` folder with `http.server` on 127.0.0.1 on a free port and prints the address, because browsers block JSON loaded from `file://`. Register it as a console script, as the study-template skill shows.

## Charts

Charts use Apache ECharts 5.5.1 from jsDelivr, `https://cdn.jsdelivr.net/npm/echarts@5.5.1/dist/echarts.min.js`:

- the SVG renderer and the page's serif font;
- legend `itemGap: 28` and crosshair tooltips;
- no dual axes: split such a chart into a chart and a table row instead;
- blue `#2a78d6` and orange `#eb6834` as the main colours, and a blue–red diverging scale with a grey midpoint for heat maps;
- growth charts on a log scale, starting at 1, with the benchmark drawn in grey.

The charts a study usually needs are the growth of the headline strategy against its benchmark, its drawdown, a calendar grid of monthly excess returns, and a heat map or table of every variant.

## Checking it

1. Show it to the user with `preview_site`, giving the `site` folder; they can open it from the Projects page on their phone or computer.
2. Look at every part yourself with `screenshot_page`, at full height and in pieces, at desktop width and at 400px. Fix what looks wrong and check again.
3. Check that a deep link loads the right view, and that its numbers match the results tables.
4. Check that a built wheel contains the site, with `pip wheel --no-deps .`.

## Publishing

Publishing happens only after the user passes the Publish gate, and every step below is approved by the user on a card.

1. Make the repository public with `github_make_public`, so the page's "data and code availability" section can link to it.
2. Publish the site with `publish_site`, giving the `site` folder. It checks every file for links, credential files and secrets, copies the site to `https://tradingmachine.co.in/papers/<study>/`, adds it to the website's home page, and sets the repository's homepage to the page's address. The page is live as soon as the call returns.
3. Tell the user the address.
4. At each monthly upkeep, after rebuilding the snapshot, call `publish_site` again. It replaces the earlier version at the same address.

Check the same folder with `screenshot_page` and `preview_site` before publishing; the website serves exactly those files. After publishing, `web_fetch` on the live address should show a string from your latest change.
