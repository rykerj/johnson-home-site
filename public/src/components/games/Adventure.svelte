<script>
  let node = $state('start');

  const story = {
    start: {
      text:
        'Saturday, 7:04 AM. The garage door is stuck halfway open and your car is ' +
        'committed to staying outside. You could force it, probe the track, or ' +
        'reach for the breaker panel. There is also the coffee mug — three sips ' +
        'deep, cooling.',
      choices: [
        { id: 'force', label: 'Force it open' },
        { id: 'track', label: 'Probe the track' },
        { id: 'breaker', label: 'Check the breaker' },
        { id: 'mug', label: 'Have the coffee first' },
      ],
    },
    force: {
      text:
        'Two hands on the door, one shoulder, and a determined grunt. The door ' +
        'grumbles — something up there gives way with a sound like a coin ' +
        'dropping into gravel.',
      choices: [
        { id: 'spring', label: 'Inspect the sound' },
        { id: 'track', label: 'Ignore it, probe the track' },
      ],
    },
    spring: {
      text:
        'A torsion spring, unseated, sitting in the corner like it meant to leave. ' +
        'Your grandfather would have said "told you so." You replace it with a ' +
        'fresh one from the shelf and the door finally moves like a door.',
      choices: [{ id: 'end_good', label: 'Close the garage, satisfied' }],
    },
    track: {
      text:
        'The track is clean — old grease, but clean. You run a finger along the ' +
        'roller and it turns true. The problem, you realize, is above you, and ' +
        'the door has one more thing to say about it.',
      choices: [
        { id: 'spring', label: 'Look up — the spring' },
        { id: 'end_coffee', label: 'Go back for the coffee' },
      ],
    },
    breaker: {
      text:
        'The panel says the opener is fine. It says that a lot. You flip the ' +
        'opener switch anyway and the door opens the whole way — and then stays ' +
        'open, because the opener is now dead and the door knows it.',
      choices: [{ id: 'end_opener', label: 'Accept the door lives manual now' }],
    },
    mug: {
      text:
        'The coffee is perfect. Three sips, warm, no rush. You stand in the ' +
        'garway doorway holding it like a trophy while the door waits. ' +
        'Seven minutes pass. The door is still stuck. Coffee first, though.',
      choices: [
        { id: 'force', label: 'Force it open' },
        { id: 'track', label: 'Probe the track' },
      ],
    },
    end_good: {
      text:
        'Ending: the fixed garage. Door moves smooth, spring is new, coffee gets ' +
        'its second cup. The car stays outside another day — no hurry.',
      choices: [{ id: 'start', label: 'Play again' }],
    },
    end_opener: {
      text:
        'Ending: the manual garage. The opener is dead, the door is wide, and ' +
        'the car stays outside forever. You kind of like it this way.',
      choices: [{ id: 'start', label: 'Play again' }],
    },
    end_coffee: {
      text:
        'Ending: the coffee breaker. You went back for the coffee and the ' +
        'morning got away from you. The door is still stuck at 9 AM. Fine.',
      choices: [{ id: 'start', label: 'Play again' }],
    },
  };

  const current = $derived(story[node]);
  const ended = $derived(node.startsWith('end_'));

  function go(id) {
    node = id;
  }
</script>

<div class="adventure">
  <p class="story">{current.text}</p>
  <div class="choices">
    {#each current.choices as c}
      <button onclick={() => go(c.id)}>{c.label}</button>
    {/each}
  </div>
  {#if ended}
    <p class="meta">☕ A short story with three endings. No wins, no score.</p>
  {/if}
</div>

<style>
  .adventure {
    max-width: 40rem;
  }
  .story {
    font-size: 1.05rem;
    line-height: 1.65;
  }
  .choices {
    display: flex;
    flex-wrap: wrap;
    gap: 0.6rem;
    margin-top: 1rem;
  }
  .choices button {
    padding: 0.5rem 0.9rem;
    border: 1px solid var(--line);
    border-radius: var(--radius);
    background: var(--surface);
    cursor: pointer;
    font: inherit;
  }
  .choices button:hover {
    border-color: var(--accent);
    text-decoration: none;
  }
  .meta {
    margin-top: 1.25rem;
    color: var(--ink-soft);
    font-size: 0.9rem;
  }
</style>