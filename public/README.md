# public/ — Astro blog (the public site)

Public family blog built with Astro. Static output, no auth, no tracking.
GitHub Actions builds `public/` and deploys it to GitHub Pages on pushes to
`main`.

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
│   └── pages/
│       ├── index.astro         # homepage: hero, recent posts, explore cards
│       ├── games.astro         # games page: clicker + text-adventure islands
│       ├── amway.astro         # Amway link page (family store slot + brand/category links)
│       └── blog/
│           ├── index.astro     # blog index (published posts, newest first)
│           └── [slug].astro    # individual post pages (dynamic route)
│   ├── components/games/       # Svelte islands (clicker, adventure)
│   │   ├── Clicker.svelte
│   │   └── Adventure.svelte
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

## Amway link page

`src/pages/amway.astro` is the family's link-out to the Amway store (nav: Amway).
It carries:

- A **family store** slot at the top — the featured card links to the family's
  personal Amway store URL.
- A grid of **brand & category** links (Nutrilite, Artistry, Amway Home, iCook,
  GH, Atmosphere, eSpring, full catalog) pointing at verified amway.com pages
  (site nav uses `/en_US/` paths).

**Pending owner step:** the family's personal store URL is unknown (Ryker to
supply). Set `FAMILY_STORE_URL` near the top of `src/pages/amway.astro` to the
store URL — the featured card flips from the "link coming soon" placeholder to
a live link automatically. Until then, every other link on the page is real.

## Posting workflow (P3.1)

Publishing a post is a git commit — there is no CMS:

1. Create `src/content/blog/<slug>.md` (or `.mdx`) with the frontmatter above.
   No page file needed; `[slug].astro` generates `/blog/<slug>/` at build.
2. Draft or publish: `draft: true` keeps it out of `/blog/` and the homepage
   list but still renders at its own URL with a `draft` badge (preview before
   publishing). Flip to `draft: false` (or drop the flag) to publish.
3. Commit the post + `git push`. Push to `main` triggers the GitHub Pages
   rebuild (P4.2); locally, `npm run build` in `public/` produces `dist/`.
4. Verify the build: `npm run build` exits 0 and `/blog/` lists the post.

Sample posts are committed (`welcome-to-the-family-blog.md`,
`december-project-roundup.md`, and `holiday-garden-plans.mdx` as the draft
example). RSS feed is optional and not wired yet — an `@astrojs/rss` endpoint
is a future nicety, not a requirement.

## Conventions for later cards

- **P3.2 games / P3.3 widgets / P3.4 animations** — new pages under `src/pages/`
  (games as islands: `client:*` directives inside `.astro` files).
- **Pages deploy** — the workflow in `.github/workflows/deploy-public.yml` builds
  and publishes `dist/`. In repository settings, set Pages' build source to
  **GitHub Actions**.

## Status

Scaffolded and verified (P1.6): `npm run build` exits 0, dev server renders
`/`, `/blog/<post>/`, and `/amway/`. Amway link page finalized (P1.7): styled
link-out with the family store slot pending the owner's store URL. Posting
workflow finalized (P3.1): draft/publish flow verified in the build output
(listing excludes drafts, draft page renders with badge) — 6 pages built,
exit 0.