/* Demo theme: a dive from the surface to the seafloor. All copy is fictional.
   Replace everything here to retheme. Field reference: ../../references/design-spec.md */
window.THEME = {
  lang: 'en',
  title: 'Abyssal — Signals from the Deep',
  brand: 'Abyssal',
  accent: '#7dffe0',
  loop: true,
  cta: { label: 'Dive', href: '#' },
  hint: 'Scroll to descend',
  hud: { format: 'number', suffix: ' M' },   // or { format: 'time' } with hud: '10:23'
  chapters: [
    {
      title: ['Signals', 'Below'],
      body: 'Abyssal listens to\nthe ocean we have\nnever seen',
      layout: 'hero', hud: 0, transition: 'occlude',
      scene: { kind: 'landscape', colors: ['#3f6f78', '#a9cfc9', '#07222a'] }
    },
    {
      title: ['Living', 'Archive'],
      body: 'Every reef is a record. Temperature, salt and sound are written into its growth. We read those layers before they are lost.',
      layout: 'left', hud: 40, transition: 'cells',
      scene: { kind: 'columns', colors: ['#12505a', '#3f8e8a', '#031316'] }
    },
    {
      title: ['Silent', 'Network'],
      body: 'A mesh of low power sensors drifts with the current. Each node speaks to its neighbour in short acoustic bursts, and nothing surfaces until it matters.',
      layout: 'right', hud: 1000, transition: 'fade',
      scene: { kind: 'void', colors: ['#04090d', '#10232b', '#0a1c22'] }
    },
    {
      title: ['A New', 'Kind of', 'Light'],
      body: 'Below a thousand metres the only light is made by the living. We map those flashes into a census of the dark, one pulse at a time.',
      layout: 'left', hud: 2600, transition: 'cells',
      scene: { kind: 'night', colors: ['#02050c', '#0d1b3a', '#020409'] }
    },
    {
      title: ['Mapped', 'Seafloor'],
      body: 'The floor becomes a model that anyone can query. Open data, signed at the source, updated while the ocean moves.',
      layout: 'stack', hud: 6000, transition: 'cells',
      scene: { kind: 'grid', colors: ['#4f66a8', '#5b6c9e', '#070c1c'] }
    }
  ]
};
