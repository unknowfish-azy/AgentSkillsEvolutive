/* Forest demo: 3D hero (Blender render, scroll-scrubbed) + layered 2.5D chapters.
   Fictional brand and copy. Serve over http, then open index.html?theme=forest */
window.THEME = {
  lang: 'en',
  title: 'Canopy Index — A forest, one day',
  brand: 'Canopy Index',
  accent: '#b3fd5e',
  loop: true,
  cta: { label: 'Enter', href: '#' },
  hint: 'Scroll to follow the day',
  hud: { format: 'time' },
  chapters: [
    {
      title: ['Forests', 'That Count'],
      body: 'Canopy Index keeps\na living record of\nstanding forest',
      layout: 'hero', hud: '10:20', transition: 'occlude',
      layers: ['img/forest/flight.webm', 'img/forest/s1-near.webp'], scrub: true, front: true, poster: 'img/forest/s1-scene.webp',
      scene: { kind: 'landscape', colors: ['#6d726f', '#c9beaa', '#1c2a17'] }
    },
    {
      title: ['Keeping', 'Watch'],
      body: 'Protection lasts when the people doing it can make a living. We turn their patient daily care into evidence that others can check and support.',
      layout: 'left', hud: '14:30', transition: 'cells',
      layers: ['img/forest/s2-scene.webp', 'img/forest/s2-mid.webp', 'img/forest/s2-near.webp'],
      scene: { kind: 'columns', colors: ['#7d8a86', '#b9c2ba', '#0f1a10'] }
    },
    {
      title: ['Silent', 'Work'],
      body: 'A standing forest cools the air, holds the soil and stores water. None of it sends an invoice. All of it can be observed, season after season.',
      layout: 'right', hud: '18:10', transition: 'fade',
      layers: ['img/forest/s3-scene.webp', 'img/forest/s3-near.webp'],
      scene: { kind: 'columns', colors: ['#3a3c3c', '#77797a', '#050605'] }
    },
    {
      title: ['Reading', 'The Night'],
      body: 'After dark the instruments keep listening. Sound, humidity and heat become a night log, signed where it was measured and open to anyone.',
      layout: 'left', hud: '00:40', transition: 'cells',
      layers: ['img/forest/s4-scene.webp', 'img/forest/s4-near.webp'],
      scene: { kind: 'night', colors: ['#050817', '#1b2547', '#05070d'] }
    },
    {
      title: ['A Living', 'Record'],
      body: 'Each hectare gets a history you can walk through: what stood, what changed, and who looked after it. The map grows only where the forest does.',
      layout: 'stack', hud: '06:10', transition: 'cells',
      layers: ['img/forest/s5-scene.webp', 'img/forest/s5-mid.webp'],
      scene: { kind: 'grid', colors: ['#4f66a8', '#5b6c9e', '#070c1c'] }
    }
  ]
};
