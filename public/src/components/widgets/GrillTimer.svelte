<script>
  let remaining = $state(0);
  let running = $state(false);
  let interval = $state(null);
  let minutes = $state(15);

  const presets = [5, 10, 15, 30, 45];

  function fmt(total) {
    const m = Math.floor(total / 60);
    const s = total % 60;
    return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
  }

  function start() {
    if (running) return;
    if (remaining <= 0) remaining = minutes * 60;
    running = true;
    interval = setInterval(() => {
      remaining -= 1;
      if (remaining <= 0) {
        remaining = 0;
        running = false;
        clearInterval(interval);
        interval = null;
      }
    }, 1000);
  }

  function pause() {
    running = false;
    if (interval) {
      clearInterval(interval);
      interval = null;
    }
  }

  function reset() {
    pause();
    remaining = 0;
  }

  function setMinutes(m) {
    minutes = m;
    pause();
    remaining = m * 60;
  }
</script>

<div class="widget">
  <p class="time">{fmt(remaining)}</p>
  <div class="controls">
    <button onclick={start} disabled={!running}>Start</button>
    <button onclick={pause} disabled={!running}>Pause</button>
    <button onclick={reset}>Reset</button>
  </div>
  <div class="presets">
    {#each presets as m}
      <button class:active={minutes === m} onclick={() => setMinutes(m)}>{m} min</button>
    {/each}
  </div>
  <label class="custom">
    Custom minutes
    <input type="number" min="1" max="180" bind:value={minutes} />
  </label>
  <p class="meta">
    {running ? 'Running — the baffle will not clean itself.' : remaining > 0 ? 'Paused.' : 'Set a preset or pick custom minutes.'}
  </p>
</div>

<style>
  .widget {
    max-width: 22rem;
  }
  .time {
    font-size: 3rem;
    font-variant-numeric: tabular-nums;
    margin: 0 0 0.5rem;
    letter-spacing: 0.05em;
  }
  .controls {
    display: flex;
    gap: 0.6rem;
    flex-wrap: wrap;
  }
  .controls button,
  .presets button {
    padding: 0.5rem 0.9rem;
    border: 1px solid var(--line);
    border-radius: var(--radius);
    background: var(--surface);
    cursor: pointer;
    font: inherit;
  }
  .controls button:disabled {
    opacity: 0.5;
    cursor: default;
  }
  .presets {
    display: flex;
    gap: 0.5rem;
    flex-wrap: wrap;
    margin-top: 0.75rem;
  }
  .presets button.active {
    border-color: var(--accent);
    background: var(--accent-soft);
  }
  .custom {
    display: flex;
    align-items: center;
    gap: 0.6rem;
    margin-top: 0.75rem;
    color: var(--ink-soft);
  }
  .custom input {
    width: 5rem;
    padding: 0.4rem 0.6rem;
    border: 1px solid var(--line);
    border-radius: var(--radius);
    font: inherit;
  }
  .meta {
    margin: 0.75rem 0 0;
    color: var(--ink-soft);
    font-size: 0.9rem;
  }
</style>