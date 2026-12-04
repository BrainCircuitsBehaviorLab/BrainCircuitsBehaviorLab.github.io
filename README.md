# Brain Circuits and Behavior Lab website

Source of the BCB Lab website (IDIBAPS, Barcelona), built with [Astro](https://astro.build) and deployed to GitHub Pages by GitHub Actions (`.github/workflows/deploy.yml`) on every push to `main`.

## Editing content

| What | Where |
| --- | --- |
| People (name, role, email, photo, bio) | `src/data/people.json` |
| Alumni and collaborators | `src/data/people-extra.json` |
| News posts | `src/data/news.json` |
| Publications | `src/data/publications.json` |
| Research text and figures | `src/pages/research.astro` |
| Datasets, code, talks, links | `src/pages/resources.astro` |
| Address, email, the three groups | `src/data/site.ts` |
| Images | `public/media/` |

## Run locally

```sh
npm install
npm run dev      # http://localhost:4321
npm run build    # static site in dist/
```

`scripts/import_squarespace.py` is the one-off importer used to migrate content from the old Squarespace site; it is kept for reference.
