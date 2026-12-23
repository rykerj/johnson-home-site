/**
 * Base-prefix helper for absolute hrefs in templates.
 *
 * Astro rewrites asset URLs when `base` is set, but NOT absolute hrefs
 * written in templates. The GitHub Pages project site serves the public
 * tree from /johnson-home-site/, so every absolute link must carry the
 * prefix. BASE_URL is unset ("/") locally, making this a no-op in dev.
 */
export function withBase(href) {
  const base = import.meta.env.BASE_URL?.replace(/\/$/, '') ?? '';
  return base + href;
}