/* Duneglass: one day on a silk-road desert. Fictional brand and copy.
   Chapters 1, 5, 6 are Blender renders (scripts/dune_flight.py); 2–4 are layered images.
   Serve over http, then open index.html?theme=desert */
window.THEME = {
  lang: 'en',
  title: 'Duneglass — What the sand remembers',
  brand: 'Duneglass',
  accent: '#ffd27a',
  loop: true,
  cta: { label: 'Enter', href: '#' },
  hint: 'Scroll to cross the day',
  hud: { format: 'time' },
  motion: 2.2,
  chapters: [
    {
      title: ['The Sand', 'Remembers'],
      body: 'Duneglass keeps\nthe memory of the\nold desert roads',
      layout: 'hero', hud: '06:40', transition: 'sand',
      layers: ['img/desert/dawn.webm'], scrub: true, poster: 'img/desert/dawn.webp',
      scene: { kind: 'landscape', colors: ['#2b2c3c', '#c98f55', '#3a1d0a'] }
    },
    {
      title: ['Where', 'Water Holds'],
      body: 'Every route once bent toward water. Springs decided where travellers slept, traded and turned back. We chart them first, because the rest follows.',
      layout: 'left', hud: '11:30', transition: 'cells',
      layers: ['img/desert/s2-scene.webp', 'img/desert/s2-mid.webp', 'img/desert/s2-near.webp'],
      scene: { kind: 'landscape', colors: ['#2d4a66', '#c9a86a', '#3b2a14'] }
    },
    {
      title: ['Walls Of', 'Silence'],
      body: 'Cliffs were carved into rooms, then left to the wind. Each season takes a little more. A careful record made now is what the next century can read.',
      layout: 'right', hud: '18:20', transition: 'dive',
      layers: ['img/desert/s3-scene.webp', 'img/desert/s3-near.webp'],
      scene: { kind: 'columns', colors: ['#4a423b', '#8d7d6c', '#0f0b08'] }
    },
    {
      title: ['One Ray', 'Of Colour'],
      body: 'Inside the dark, pigment survives where light rarely reaches. We photograph by the smallest dose of light, so looking does not become another kind of loss.',
      layout: 'left', hud: '21:10', transition: 'rise',
      layers: ['img/desert/s4-scene.webp', 'img/desert/s4-near.webp'],
      scene: { kind: 'void', colors: ['#080503', '#3a2411', '#1d3a34'] }
    },
    {
      title: ['Under', 'Turning', 'Skies'],
      body: 'Caravans steered by the same stars that circle tonight. Their bearings are the oldest map we hold, and it still agrees with the ground.',
      layout: 'left', hud: '00:30', transition: 'dive',
      layers: ['img/desert/night.webm'], scrub: true, poster: 'img/desert/night.webp',
      scene: { kind: 'night', colors: ['#050817', '#1b2547', '#05070d'] }
    },
    {
      title: ['Memory', 'Renewed'],
      body: 'Surveys, images and field notes join into one terrain you can walk through. Open to scholars, schools and the families who still live along the road.',
      layout: 'stack', hud: '05:10', transition: 'sand',
      layers: ['img/desert/grid.webm'], scrub: true, poster: 'img/desert/grid.webp',
      scene: { kind: 'grid', colors: ['#c8935a', '#6a5a8c', '#0a0814'] }
    }
  ]
};
