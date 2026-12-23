<script>
  let clicks = $state(0);
  let best = $state(0);
  let message = $state("Click the porch light. That's the whole game.");

  const milestones = [
    { at: 10, msg: "Ten clicks. The bulb is warming up." },
    { at: 25, msg: "Twenty-five. Someone should check the wiring." },
    { at: 50, msg: "Fifty clicks. This is a game now." },
    { at: 100, msg: "A hundred! The porch light has achieved sentience." },
    { at: 250, msg: "250. It's watching you click." },
  ];

  function light() {
    clicks += 1;
    best = Math.max(best, clicks);
    const hit = milestones.find((m) => m.at === clicks);
    if (hit) message = hit.msg;
  }
</script>

<div class="game">
  <button class="light" onclick={light} aria-label="Click the porch light">
    <span class="bulb" role="img" aria-label="porch light">💡</span>
  </button>
  <p class="count"><strong>{clicks}</strong> clicks &middot; best {best}</p>
  <p class="msg">{message}</p>
</div>

<style>
  .game {
    text-align: center;
  }
  .light {
    font-size: 4rem;
    line-height: 1;
    padding: 1rem 1.5rem;
    background: var(--surface);
    border: 1px solid var(--line);
    border-radius: var(--radius);
    cursor: pointer;
    transition: transform 0.05s ease;
  }
  .light:active {
    transform: scale(0.95);
  }
  .light:hover {
    border-color: var(--accent);
  }
  .count {
    margin: 0.75rem 0 0.25rem;
    color: var(--ink-soft);
  }
  .msg {
    margin: 0;
    min-height: 2.5em;
    color: var(--ink-soft);
    font-style: italic;
  }
</style>