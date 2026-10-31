---
name: companion-site
description: How to build a study's companion web page, the static, paper-styled interactive page the user chose for every study, published on GitHub Pages after approval. Use it at the Companion site stage.
---

# Companion site

Every study gets a companion web page: a static page that reads like a research paper and lets a reader explore every variant of the study. The user described the first one built this way as "perfect", so build each new page to the same design, described in full below.

## What the page is

- **It is a static page.** It is not Streamlit and has no server. It is served from GitHub Pages, which needs a public repository.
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
- **The page is light only.** Write no `prefers-color-scheme: dark` block. If the user reports a dark page, it is a cached stylesheet, because Pages caches for 10 minutes: ask them to hard-refresh with Ctrl+Shift+R before changing anything.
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
.github/workflows/pages.yml     builds GitHub Pages from src/<package>/site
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

1. Add `.github/workflows/pages.yml` to the study before the gate:

   ```yaml
   name: Pages
   on:
     push:
       branches:
         - main
       paths:
         - src/<package>/site/**
         - .github/workflows/pages.yml
     workflow_dispatch:
   permissions:
     contents: read
     pages: write
     id-token: write
   concurrency:
     group: pages
     cancel-in-progress: true
   jobs:
     deploy:
       runs-on: ubuntu-latest
       environment:
         name: github-pages
         url: ${{ steps.deployment.outputs.page_url }}
       steps:
         - uses: actions/checkout@v4
         - uses: actions/configure-pages@v5
         - uses: actions/upload-pages-artifact@v3
           with:
             path: src/<package>/site
         - id: deployment
           uses: actions/deploy-pages@v4
   ```

2. Make the repository public with `github_make_public`.
3. Turn on Pages with `github_enable_pages`, which also sets the repository's homepage to the page's address and starts the first build.
4. When the build has had a few minutes, fetch the live address with `web_fetch` and check that it shows a string from your latest change. Tell the user the address.
