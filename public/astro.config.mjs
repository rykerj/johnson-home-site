// @ts-check
import { defineConfig } from 'astro/config';
import mdx from '@astrojs/mdx';
import svelte from '@astrojs/svelte';

export default defineConfig({
  site: 'https://rykerj.github.io',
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