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
  site: 'https://johnson-sites.local', // placeholder until P4.2 finalizes Pages URL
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