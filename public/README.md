# public/ — Astro blog (the public site)

Public family blog built with Astro. Static output, no auth, no tracking.
Built in card **P1.6**; deployed to GitHub Pages in a later card (P4.2).

## Run it

```bash
cd public
npm install        # once
npm run dev        # dev server at http://localhost:4321
npm run build      # static output in dist/
npm run preview    # serve the built dist/ locally
```

Requires Node 18+ (dev/tested on Node 22). `node_modules/`, `dist/`, and
`.astro/` are gitignored by the repo-root `.gitignore`.

## Structure

```
public/
├── package.json            # dev/build/preview scripts; astro + @astrojs/mdx
├── astro.config.mjs        # MDX integration, shiki theme, dev port
├── tsconfig.json
├── src/
│   ├── content.config.ts   # blog collection: glob loader + zod schema
│   ├── styles/global.css   # the whole theme (warm paper + terracotta)
│   ├── layouts/Base.astro  # html shell: header nav, footer, meta
│   ├── pages/
│   │   ├── index.astro         # homepage: hero, recent posts, explore cards
│   │   ├── amway.astro         # Amway store link page (placeholder links)
│   │   └── blog/
│   │       ├── index.astro     # blog index (published posts, newest first)
│   │       └── [slug].astro    # individual post pages (dynamic route)
│   └── content/blog/       # posts (markdown + MDX)
│       ├── welcome-to-the-family-blog.md
│       ├── december-project-roundup.md
│       └── holiday-garden-plans.mdx   # draft example
└── dist/                   # build output (gitignored)
```

Routes: `/`, `/blog/`, `/blog/<post-slug>/`, `/amway/`. Post URLs come from
the filename, so `december-project-roundup.md` → `/blog/december-project-roundup/`.

## Adding a post

1. Create `src/content/blog/<slug>.md` (or `.mdx`).
2. Frontmatter conventions (schema enforced in `src/content.config.ts`):

```yaml
---
title: Post title            # required
date: 2026-12-21              # required, YYYY-MM-DD
draft: false                  # optional, default false; true = hidden from /blog
description: One-line summary # optional; used on cards and meta description
---
```

3. That's it — no page file needed; `[slug].astro` generates the route at build.
4. A draft with `draft: true` stays out of listings but can still be checked by
   visiting its URL directly on the dev server.

Posts are markdown or MDX (the `@astrojs/mdx` integration is enabled), so MDX
components/HTML elements work inside posts.

## Conventions for later cards

- **P3.1 posting workflow** — posts live in this repo; publish = commit + push.
- **P3.2 games / P3.3 widgets / P3.4 animations** — new pages under `src/pages/`
  (games as islands: `client:*` directives inside `.astro` files).
- **P4.2 deploy** — set the real `site` URL in `astro.config.mjs` (and `base`
  if served from a subpath), then ship `dist/` to GitHub Pages.

## Status

Scaffolded and verified (P1.6): `npm run build` exits 0, dev server renders
`/`, `/blog/<post>/`, and `/amway/`.