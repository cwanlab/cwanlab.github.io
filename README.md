# CWan Lab website

Source of **[cwanlab.github.io](https://cwanlab.github.io)**, the website of CWan Lab (常万实验室) at the University of Chicago.

The site is plain [Jekyll](https://jekyllrb.com/), built by GitHub Pages. There is no build step: edit a file, push to `master`, and the site updates in a minute or two.

The previous site (2024–2026) is archived at [cwanlab.github.io/archive](https://cwanlab.github.io/archive/) ([source](https://github.com/cwanlab/archive)).

---

## Updating the site

Most content lives in `_data/` as YAML. Each file starts with a short comment that explains its fields.

| To change | Edit |
|---|---|
| News | `_data/news.yml` |
| Publications | `_data/publications.yml` |
| Research directions | `_data/research.yml` |
| Members and alumni | `_data/members.yml` |
| Funding | `_data/funding.yml` |
| Talks | `talks.md` |
| Teaching | `teaching.md` |
| Openings and contact | `openings.html` |
| PI bio and CV | `cv.md` |
| Lab name, PI details, menu | `_config.yml` |

### Add a news item

Put new items at the top of `_data/news.yml`:

```yaml
- date: "Dec 2026"
  tag: paper          # paper · award · people · talk · funding (sets the badge colour)
  text: 'Our paper [Paper title in sentence case](https://link) has been accepted by **Venue 2027**.'
```

The home page shows the six newest items. The rest are listed under "Show all news".

### Add a paper

Put new papers at the top of `_data/publications.yml`:

```yaml
- theme: spatial      # spatial · graph · clinical (the research direction, see research.yml)
  year: 2027
  title: "Paper title in sentence case"
  authors: "First Author, Second Author, Guihong C. Wan"
  venue: "Journal or conference"
  figure: /images/papers/short-name.jpg     # optional; papers with a figure also appear on Home
  figure_credit: 'Fig. 1 from Author et al., Venue 2027, CC BY 4.0.'
  tags: [keyword, keyword]
  links:
    Paper: "https://…"
    Code: "https://…"
```

- **Author names:** Dr. Wan's name is highlighted automatically. Mark equal contribution with `*` and add `equal: true`.
- **Figures:** put them in `images/papers/`.

### Add a member

Add the person to a group in `_data/members.yml`:

- `name` and `role` are required.
- `photo` is optional: a 640×640 square in `images/people/`. Without one, the page shows initials.
- `url` is optional: a personal homepage, otherwise LinkedIn.

When someone leaves, move them to `alumni` and add `year`, `was` and `next`.

---

## Preview locally

```bash
gem install jekyll jekyll-seo-tag jekyll-sitemap jekyll-redirect-from webrick
JEKYLL_NO_BUNDLER_REQUIRE=true jekyll serve
```

Then open <http://localhost:4000>.

## Layout of the repository

```
_data/          content (news, publications, members, research, funding)
_includes/      page parts: header, footer, logo SVGs, paper row, news item
_layouts/       page templates
assets/         site.css and site.js
images/         logo, people/, papers/
scripts/        make_art.py, which generates the logo SVGs
*.html, *.md    one file per page
```

---

## Design notes

- **Look.** White pages set in Inter, with the teal and navy of the lab mark as accents. Inner pages have no visible title, because the menu already highlights the current page.
- **Influences.** Ideas come from several lab sites:
  - [Hao AI Lab](https://haoailab.com/): quiet pages and a sponsors row.
  - [JHU LDR](https://jhuldr.github.io/): research directions, and a figure beside each paper.
  - [CMU L3 Lab](https://cmu-l3.github.io/): a label on the left with content on the right, and a slowly drifting strip of paper cards.
  - Yuzhe Yang's lab at UCLA: one-line news items.
- **Logo.**
  - **How it is drawn:** `scripts/make_art.py` traces the lab mark (`images/cwan-mark.png`) into three parts: C, molecule and W. Each part has two versions: a solid shape, and a field of "cells" like a tissue section, linked by a spatial graph.
  - **How it moves:** while the cursor is near, a part turns into its cells, which move with spring physics, after the [UW IDL](https://idl.uw.edu/) mark.
  - **Regenerating it:** run `python3 scripts/make_art.py`. It needs numpy, Pillow, opencv-python, fonttools and `brew install potrace`.
- **Fresh pages.** Browsers cache pages for about ten minutes. Each page compares its build time with `build.txt` and reloads once if the site has been rebuilt since.
- **Hosting.** `url` and `baseurl` are left unset, so GitHub Pages fills them in. The same files work at `cwanlab.github.io` and at `cwanlab.github.io/<repo>/`.
