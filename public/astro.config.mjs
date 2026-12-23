// @ts-check
import { defineConfig } from 'astro/config';
import mdx from '@astrojs/mdx';

export default defineConfig({
  site: 'https://rykerj.github.io',
  base: '/johnson-home-site/',
  integrations: [mdx()],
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