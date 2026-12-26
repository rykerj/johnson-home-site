<script>
  import { onMount } from 'svelte';
  /**
   * Theme toggle island.
   *
   * Three states live in CSS: no data-theme attribute = auto (follows
   * prefers-color-scheme), data-theme="light"|"dark" = pinned. This button
   * only ever pins: it reads the effective theme, flips it, persists the
   * choice in localStorage, and keeps the theme-color meta in sync.
   */
  let theme = $state('light');

  function effectiveTheme() {
    const pinned = document.documentElement.getAttribute('data-theme');
    if (pinned === 'light' || pinned === 'dark') return pinned;
    return window.matchMedia('(prefers-color-scheme: dark)').matches
      ? 'dark'
      : 'light';
  }

  function applyTheme(next) {
    document.documentElement.setAttribute('data-theme', next);
    try {
      localStorage.setItem('johnson-theme', next);
    } catch (e) {
      /* storage unavailable (private mode) — theme still applies */
    }
    const meta = document.getElementById('theme-color');
    if (meta) {
      meta.setAttribute('content', next === 'dark' ? '#1c1917' : '#faf7f2');
    }
  }

  onMount(() => {
    theme = effectiveTheme();
  });

  function toggle() {
    theme = effectiveTheme() === 'dark' ? 'light' : 'dark';
    applyTheme(theme);
  }
</script>

<button
  class="theme-toggle"
  type="button"
  onclick={toggle}
  aria-label={theme === 'dark' ? 'Switch theme to light' : 'Switch theme to dark'}
  title={theme === 'dark' ? 'Light theme' : 'Dark theme'}
>
  {#if theme === 'dark'}
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true">
      <circle cx="12" cy="12" r="4" />
      <path d="M12 2v2" />
      <path d="M12 20v2" />
      <path d="m4.93 4.93 1.41 1.41" />
      <path d="m17.66 17.66 1.41 1.41" />
      <path d="M2 12h2" />
      <path d="M20 12h2" />
      <path d="m19.07 4.93-1.41 1.41" />
      <path d="m6.34 17.66-1.41 1.41" />
    </svg>
  {:else}
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z" />
    </svg>
  {/if}
</button>