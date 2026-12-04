# Maintaining eigensound.com

The site is plain Jekyll, built by GitHub Pages on every push to `main`.
Nothing needs installing. Content lives in small files under `_data/`.

| To do this | Edit this |
| --- | --- |
| Add or change an instrument or tool | `_data/instruments.yml` |
| Choose the featured cards | `featured: true` in `_data/instruments.yml`, or the topic `eigensound-featured` on a GitHub repo |
| Choose which featured card pulses | `spotlight: true`, or the topic `eigensound-spotlight` |
| Add a hand-written news item | `_data/news.yml` |
| Change a paper's title, status, abstract, links | `_data/papers.yml` |
| Add a video | `_data/videos.yml` |
| Write an article | copy `_drafts/article-template.md` to `_posts/YYYY-MM-DD-title.md` |
| Link an existing guide in the article list | `_data/articles.yml` |
| Change the warm colour, pulse style, "recently updated" marker | `hub:` in `_config.yml` |
| Change navigation | `_data/nav.yml` |

## What updates by itself

`.github/workflows/update-data.yml` runs `scripts/update_data.py` once a day
and saves the result into two files:

- `_data/github.json` — public repos of the owners and repos listed in
  `scripts/sources.json`, with their topics, last push dates, and news
  (new repositories and releases).
- `_data/papers_auto.json` — latest draft number and last-changed date of
  each folder under `papers/`.

The site reads only these saved files. If the workflow stops, the site keeps
showing the last saved state; start it again from the Actions tab
("Update site data" → "Run workflow").

## Repo topics

Set on a repository's GitHub page (About → Topics):

- `eigensound-featured` — show in the Featured row
- `eigensound-spotlight` — the featured card with the warm pulse
- `eigensound-hide` — keep the repo off the site
- `field-quantum`, `field-geometry`, `field-physics`, `field-image`,
  `field-tools` — catalogue field. A repo with a field topic appears in the
  catalogue even without an entry in `_data/instruments.yml`; give it an entry
  with `repo: owner/name` when it should have its own icon or text.

The Featured row shows at most `hub.featured_max` cards; entries in
`_data/instruments.yml` come first, in file order. To drive featuring from
topics alone, remove the `featured:` lines from that file.

## When an instrument moves to its own repo

1. Set the new repo's Website field and topics.
2. In `_data/instruments.yml`, point `url` at the new address and add
   `repo: owner/name` (or delete the entry and rely on the topics).
3. Leave a small redirect page at the old address so old links keep working.
