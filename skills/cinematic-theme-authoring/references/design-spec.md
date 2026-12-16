# Design spec

Values are for a 1280×720 viewport; the template scales them with `vw` and `clamp()`.

## Tokens

| Token | Value | Use |
|---|---|---|
| accent | one light, high-chroma color (default `#b3fd5e`) | titles, bullet, brackets, transition edges |
| ink | `#e9ece8` | body, HUD |
| line | ink at 38% | decorative hairlines |
| background | `#090b0c` | fallback, behind canvas |
| display face | neo-grotesque 500 (Inter Tight; Noto Sans SC) | titles |
| mono face | IBM Plex Mono 500 | body, HUD, buttons |

Accent choices that hold up on dark scenes: `#b3fd5e` lime, `#7dffe0` aqua,
`#f2c46d` amber, `#ff8a5c` coral, `#c9b6ff` lilac.

## Type

| Element | Size | Line height | Notes |
|---|---|---|---|
| hero title | 9.4vw (≈120px) | 0.91 | uppercase, tracking −0.02em |
| chapter title | 6.7vw (≈86px) | 0.93 | each line indented differently |
| body | ≈12–15px | 1.3 | uppercase mono, ≤36ch, 7px accent square |
| HUD | 11–12px | — | tabular numerals |

The contrast between a huge title and tiny body copy is the core of the look.
Do not add intermediate sizes.

## Screen anatomy

- Top left: brand. Top right: one button framed by chamfered corner brackets.
- Right edge: ruler ticks, the live readout and a short marker line.
- Behind everything: a very faint double circle (a lens or scope), small `+` ticks
  top and bottom, vignette, film grain.
- Near each title: one thin chamfered line that draws in after the title.
- By the cursor: a small accent-filled hint label.

## Motion

| Event | Duration | Detail |
|---|---|---|
| title in | 0.55s per line, 0.2s stagger | shards resolve left to right |
| title out | same, reversed | starts when the transition starts |
| body in | 0.35s after 0.4s delay | opacity only |
| decorative line | 0.7s after 0.35s | wipes in |
| chapter hold | first 68% of its scroll | slow camera push-in |
| transition | last 32% | next title begins at 70% of it |
| scroll smoothing | exponential, rate 5/s | |

## Transitions

- `cells` — a diagonal band of irregular cells sweeps upward, refracting what is
  behind it, with accent-lit edges. The new scene is revealed below the band. Signature move.
- `sand` — the camera flies into a dust storm; a dune crest rushes past the lens (deserts, wind).
- `rise` — the camera cranes upward into the next scene (ground to sky).
- `dive` — the camera punches through the middle of the frame (entering a cave, a door, a screen).
- Optional theme field `motion` (default 1) scales how far image layers push in while a chapter holds.
- `occlude` — foreground silhouettes pass close to the camera and hide the swap.
- `fade` — dip through darkness. Use before a quiet, text-heavy chapter.

## Theme file

```js
window.THEME = {
  lang: 'en',                      // 'zh' adjusts title and body spacing
  title: 'Browser tab title',
  brand: 'Name',
  accent: '#b3fd5e',
  loop: true,                      // last chapter flows back into the first
  cta: { label: 'Enter', href: '#' },
  hint: 'Scroll to explore',       // cursor label; omit to disable
  hud: { format: 'time' },         // or { format: 'number', prefix: '', suffix: ' M' }
  chapters: [{
    title: ['Two', 'Lines'],
    body: 'One short paragraph.',  // \n forces breaks
    layout: 'hero',                // hero | left | center | right | stack
    hud: '10:23',                  // 'HH:MM' for time, a number otherwise
    transition: 'cells',           // how this chapter leaves: cells | occlude | fade | sand | rise | dive
    scene: { kind: 'landscape', colors: ['#sky', '#horizon', '#ground'] },
    layers: ['bg.webp', 'mid.webp', 'near.webp'],  // optional, replaces the scene; 1–3 planes, far to near
                                   // images or video; cutouts need alpha. `media: 'a.jpg'` = one layer
    front: false,                  // draw the nearest layer over the title (it must leave the words readable)
    scrub: false,                  // video only: scroll drives playback
    poster: 'still.webp'           // still image for reduced-motion / no-WebGL when layer 1 is video
  }]
};
```

Use real hex values in `colors` (6 digits).

| Scene kind | Looks like | Good for |
|---|---|---|
| `landscape` | layered misty ridges and a winding path | openings, place |
| `columns` | foggy vertical silhouettes | forest, city, kelp, machinery |
| `night` | rotating star trails over a ridge | time passing, scale |
| `grid` | wave mesh in perspective | data, technology, future |
| `void` | near-black with a soft glow | dense explanation |

Scrubbed video must be encoded with frequent keyframes or seeking stutters:
`ffmpeg -i in.mp4 -an -g 1 -crf 23 -movflags +faststart out.mp4`

## Layer motion

| Plane | Depth | Zoom over one chapter | Pointer shift |
|---|---|---|---|
| background | 0.25 | about 4.5% | 0.5% |
| midground | 0.6 | about 11% | 1.2% |
| foreground | 1.0 | about 18% | 2% |

With two layers the second moves at 0.6. All layers of a chapter share one aspect
ratio (16:9), and are overscanned so edges do not show.

## Limits

2D scenes are stylised shaders. 2.5D moves flat planes; the camera cannot orbit.
3D chapters are pre-rendered video, so the viewer cannot look around, and phones
crop the 16:9 frame at the sides.
