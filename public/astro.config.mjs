// @ts-check
import { defineConfig } from 'astro/config';
import mdx from '@astrojs/mdx';
import svelte from '@astrojs/svelte';

/**
 * Public family blog. Static output, deployed to GitHub Pages (P4.2).
 * `site` stays unset until the Pages URL is finalized in P4.2 —
 * set it there and add a `base` if the project is served from a
 * subpath (e.g. /johnson-sites/).
 */
export default defineConfig({
  site: 'https://rykerj.github.io',
  // Subpath base for the GitHub Pages project site; the deploy
  // workflow sets PUBLIC_BASE=/johnson-home-site/ on the build step.
  // Unset locally so `astro dev` serves from / (no prefix friction).
  base: process.env.PUBLIC_BASE || undefined,
  integrations: [mdx(), svelte()],
  markdown: {
    shikiConfig: {
      theme: 'github-dark',
    },
  },
  dev: {
    port: 4321,
    strictPort: true,
  },
});