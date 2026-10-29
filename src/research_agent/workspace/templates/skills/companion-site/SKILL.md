---
name: companion-site
description: How to build a study's companion web page, the static, paper-styled interactive page the user chose for every study, published on GitHub Pages after approval. Use it at the Companion site stage.
---

# Companion site

Every study gets the same kind of companion web page as the Jegadeesh and Titman study, which the user called "perfect". It is live at https://pramodathani.github.io/jegadeesh-titman-momentum-india/. Its source is public at https://github.com/pramodathani/jegadeesh-titman-momentum-india, and on this machine its clone is under `~/Projects/research/jstor/jegadeesh_and_titman/`. Copy these files and adapt them:

- `src/jegadeesh_titman_india/site/index.html`, `style.css` and `app.js`;
- `src/jegadeesh_titman_india/site_server.py`;
- `src/jegadeesh_titman_india/momentum/site_snapshot.py`;
- `src/jegadeesh_titman_india/scripts/build_snapshot.py`;
- `.github/workflows/pages.yml`.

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
- **Tables** look like a journal's, with horizontal rules only: 2px at the top and bottom, 1px under the header, and no vertical lines.
- **Typography:** Times New Roman, falling back to Tinos from Google Fonts and then Liberation Serif. Share symbols use JetBrains Mono. The text column is 760px wide, with 17px body text and justified paragraphs. The controls sit in a sticky, boxed "specification" panel.
- **The page is light only.** Write no `prefers-color-scheme: dark` block. If the user reports a dark page, it is a cached stylesheet, because Pages caches for 10 minutes: ask them to hard-refresh with Ctrl+Shift+R before changing anything.

## How it is built

- The site lives inside the package at `src/<package>/site/`, so it ships in the wheel.
- Its data is in `site/data/` as compact JSON written by `scripts/build_snapshot.py` from derived results only, never raw exchange data. Store the smallest building blocks, such as cohorts rather than holdings, and compute views in the browser. The backtesting engine's `PerformanceReport.to_dict()` and `result.json` give curves, drawdowns and a monthly grid ready to use.
- `.gitignore` rules for raw data must be anchored (`/data/`, `/pdf/`), or they hide `site/data/`.
- For running it locally, add a console script, such as `jt-momentum-app`, that serves the folder with `http.server` on 127.0.0.1 on a free port, because browsers block JSON loaded from `file://`.
- Keep the page's state in the URL hash, such as `#j12-k3-skip5-top500`, so every view can be linked. Every summary number uses the same common sample as the README.
- **Charts** use Apache ECharts 5.5.1 from jsDelivr:
  - the SVG renderer and the page's serif font;
  - legend `itemGap: 28` and crosshair tooltips;
  - no dual axes: split such a chart into a chart and a table row instead;
  - blue `#2a78d6` and orange `#eb6834` as the main colours, and a blue–red diverging scale with a grey midpoint.

## Checking it

1. Serve it with a preview job, for example `job_start` running `python -m http.server` in the site folder.
2. Look at every part with `screenshot_page`, at full height and in pieces. Fix what looks wrong and check again.
3. Check that a built wheel contains the site, with `pip wheel --no-deps .`.

## Publishing

Publishing happens only after the user passes the Publish gate. The steps that worked:

1. `pages.yml` uses configure-pages@v5, upload-pages-artifact@v3 with `path: src/<package>/site`, and deploy-pages@v4. It runs on pushes that touch the site, and on demand.
2. Make the repository public with `gh api -X PATCH repos/<owner>/<repo> -f visibility=public`.
3. Enable Pages with `gh api -X POST repos/<owner>/<repo>/pages -f build_type=workflow`, and set the homepage with `gh repo edit --homepage <pages url>`.
4. Run `gh workflow run pages.yml` and `gh run watch <id> --exit-status`, then `curl` the live address for a string from the change.
5. Add the study's row and section to the user's GitHub profile README, the repository `pramodathani/pramodathani`.
