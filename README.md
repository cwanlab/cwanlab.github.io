# CWan Lab website (redesign, v1)

Redesign of [cwanlab.github.io](https://cwanlab.github.io). Plain Jekyll, built by GitHub Pages — no build step needed.

## Design

Plain white pages in Inter; the teal and navy of the lab mark are the main accents. Ideas come
from several lab sites rather than one: [Hao AI Lab](https://haoailab.com/) (quiet pages,
sponsors), [JHU LDR](https://jhuldr.github.io/) (research directions with icons; a figure beside
each paper), [CMU L3 Lab](https://cmu-l3.github.io/) (a small label on the left, content on the
right; a carousel that advances by itself and stops while pointed at) and
Yuzhe Yang's lab at UCLA (one large slide per paper with arrows and
dots; one-line news with the paper title as the link).

The header logo is the lab's own mark (`images/cwan-mark.png`, cropped from the logo slide)
with "CWan Lab" in Arial Bold under it. `scripts/make_art.py` splits the mark into its three
parts (C, molecule, W) and writes each part twice: as a solid outline and as cells of a
tissue section: scattered cells with a nucleus, in three shades of the part's colour that
cluster like cell types, joined to their neighbours by a spatial graph. A part is solid at rest
and blends into its cells while the cursor is near it; the cells move like the
[UW IDL](https://idl.uw.edu/) mark (spring physics) and the graph edges follow them. The footer and favicon use the mark alone.

On the home page, research directions and papers are one component: the three directions are
tabs, the papers that have a figure are slides, and each follows the other.

Type scale: lab name 44px on the home page, row labels 17px, body 16px. Inner pages have no
visible title because the menu highlights the current page.

## Editing content

Almost everything lives in `_data/` — edit the YAML and push.

| What | File |
|---|---|
| News (home shows the latest 6; "Show all news" opens the rest; the paper title is the link) | `_data/news.yml` |
| Publications (titles in sentence case; 2026+ get `figure`, `figure_credit`, `tags`; figures in `images/papers/`; every paper with a `figure` is a slide on Home, under its `theme`) | `_data/publications.yml` |
| Research directions (`short_title` and `home` for the Home tabs; `title`, `blurb`, `items` for the Research page) | `_data/research.yml` |
| Members & alumni | `_data/members.yml` (`photo:` is the largest square of the photo as sent, half-body, 640×640, in `images/people/`; optional `url:`) |
| Funding (shown on Research; sponsors line on Home) | `_data/funding.yml` |
| Talks page | `talks.md` |
| Teaching page | `teaching.md` |
| Openings & contact | `openings.html` |
| PI bio / CV (opened from the PI's name on the Group page) | `cv.md` |
| Site name, PI info, navigation | `_config.yml` |

To regenerate the logo:

```bash
python3 scripts/make_art.py     # needs numpy, Pillow, opencv-python, fonttools; brew install potrace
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
