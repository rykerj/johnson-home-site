/**
 * Build-time reading-time estimate for blog posts: ~200 wpm, min 1 minute.
 * Word count comes from the loaded entry's body (content-layer API).
 */
export function readMinutes(body) {
  const words = (body ?? '').trim().split(/\s+/).filter(Boolean).length;
  return Math.max(1, Math.ceil(words / 200));
}