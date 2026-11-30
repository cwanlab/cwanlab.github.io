# CWan Lab website (redesign, v1)

Redesign of [cwanlab.github.io](https://cwanlab.github.io). Plain Jekyll, built by GitHub Pages — no build step needed.

## Design

Plain white pages in Inter; the maroon/blue of the dot-grid "cw" logo (after the
[UW IDL](https://idl.uw.edu/) mark) are the only accents. Ideas come from several lab sites
rather than one: [Hao AI Lab](https://haoailab.com/) (quiet pages, one-line news, sponsors),
[JHU LDR](https://jhuldr.github.io/) (research directions on an axis, vertical here; a figure
beside each paper) and [CMU L3 Lab](https://cmu-l3.github.io/) (a small label on the left,
content on the right).

Type scale: lab name 44px on the home page and 23px in the header, row labels 17px, body 16px.
Nothing is said twice: the home page header shows only the logo (the name is in the hero), and
inner pages have no visible title because the menu highlights the current page.

## Editing content

Almost everything lives in `_data/` — edit the YAML and push.

| What | File |
|---|---|
| News (home shows the latest 6; "Show all news" opens the rest) | `_data/news.yml` |
| Lab photo on Home (first entry) | `_data/photos.yml`, images in `images/lab/` |
| Publications (2026+ get `figure`, `figure_credit`, `tags`; figures in `images/papers/`; `selected: true` puts a paper on Home) | `_data/publications.yml` |
| Research directions (`short_title` and `home` for the Home axis; `title`, `blurb`, `items` for the Research page) | `_data/research.yml` |
| Members & alumni | `_data/members.yml` (`photo:` is the largest square of the photo as sent, half-body, 640×640, in `images/people/`; optional `url:`) |
| Funding (shown on Research; sponsors line on Home) | `_data/funding.yml` |
| Talks & Teaching page | `talks.md` |
| Openings & contact | `openings.html` |
| PI bio / CV | `cv.md` |
| Site name, PI info, navigation | `_config.yml` |

To regenerate the logo:

```bash
python3 scripts/make_art.py images
```

## Preview locally

```bash
gem install jekyll jekyll-seo-tag jekyll-sitemap jekyll-redirect-from webrick
JEKYLL_NO_BUNDLER_REQUIRE=true jekyll serve
```

## Seeing changes right away

Browsers keep each page for ten minutes. Every page carries its build time and, on load,
compares it with `build.txt`; if the site has been rebuilt since, the page reloads itself once.

## Where it is served

`url` and `baseurl` are not set in `_config.yml`; GitHub Pages fills them in from the repository.
The same files therefore work in any repository of the lab account (served at
`cwanlab.github.io/<repo>/`) and in `cwanlab/cwanlab.github.io` itself.
