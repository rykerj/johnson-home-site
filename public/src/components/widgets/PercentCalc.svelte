<script>
  let mode = $state('of');
  let a = $state('');
  let b = $state('');

  const modes = [
    { id: 'of', label: 'X% of Y', hint: '18% of 84.50' },
    { id: 'what', label: 'X is what % of Y', hint: '12.50 of 50' },
    { id: 'change', label: 'Percent change X → Y', hint: '40 → 50' },
  ];

  function num(s) {
    const v = parseFloat(s);
    return Number.isFinite(v) ? v : null;
  }

  const result = $derived.by(() => {
    const x = num(a);
    const y = num(b);
    if (x === null || y === null) return null;
    if (mode === 'of') return `${(x / 100) * y}`;
    if (mode === 'what') return `${(x / y) * 100}%`;
    if (y === 0) return null;
    return `${((y - x) / Math.abs(x)) * 100}%`;
  });
</script>

<div class="widget">
  <div class="modes">
    {#each modes as m}
      <button class:active={mode === m.id} onclick={() => (mode = m.id)}>{m.label}</button>
    {/each}
  </div>
  <label class="row">
    <span class="hint">{modes.find((m) => m.id === mode).hint}</span>
    <input type="number" step="any" placeholder="X" bind:value={a} />
    <input type="number" step="any" placeholder="Y" bind:value={b} />
  </label>
  <p class="result">{result === null ? 'Fill in both numbers.' : result}</p>
</div>

<style>
  .widget {
    max-width: 26rem;
  }
  .modes {
    display: flex;
    gap: 0.5rem;
    flex-wrap: wrap;
    margin-bottom: 0.75rem;
  }
  .modes button {
    padding: 0.45rem 0.8rem;
    border: 1px solid var(--line);
    border-radius: var(--radius);
    background: var(--surface);
    cursor: pointer;
    font: inherit;
    font-size: 0.9rem;
  }
  .modes button.active {
    border-color: var(--accent);
    background: var(--accent-soft);
  }
  .row {
    display: flex;
    align-items: center;
    gap: 0.6rem;
    flex-wrap: wrap;
  }
  .hint {
    color: var(--ink-soft);
    font-size: 0.85rem;
  }
  .row input {
    width: 7rem;
    padding: 0.5rem 0.7rem;
    border: 1px solid var(--line);
    border-radius: var(--radius);
    font: inherit;
  }
  .result {
    margin: 0.75rem 0 0;
    font-size: 1.3rem;
    font-variant-numeric: tabular-nums;
  }
</style>