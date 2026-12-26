import { defineCollection, z } from 'astro:content';
import { glob } from 'astro/loaders';

/**
 * Blog collection — markdown/mdx posts in src/content/blog/.
 * Frontmatter conventions (documented in README.md):
 *   title   (required) post title
 *   date    (required) publish date, YYYY-MM-DD
 *   draft   (optional, default false) true = excluded from /blog listing
 *   description (optional) used for cards/meta description
 *   tags    (optional, default []) topic chips shown on the blog index
 */
const blog = defineCollection({
  loader: glob({ base: './src/content/blog', pattern: '**/*.{md,mdx}' }),
  schema: z.object({
    title: z.string(),
    date: z.coerce.date(),
    draft: z.boolean().default(false),
    description: z.string().optional(),
    tags: z.array(z.string()).default([]),
  }),
});

export const collections = { blog };