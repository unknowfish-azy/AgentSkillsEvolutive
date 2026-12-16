---
name: cinematic-scroll-story
description: Build a full-screen cinematic scroll-storytelling website for any topic — 2D shader, 2.5D layered parallax or 3D pre-rendered backgrounds that move as you scroll, huge staggered accent-color titles that decode in, monospace body copy, a HUD (clock/depth/year readout), and cell-wipe / occlusion / fade transitions. Use when asked for an immersive, award-style, "one scene per scroll" landing page or brand story. Not for dashboards, docs, shops or long-form reading.
---

# Cinematic Scroll Story

The page is one continuous camera shot. Scrolling moves through chapters of a single
journey; a readout in the corner shows where you are on that journey.

**Do not write the engine yourself.** `assets/template/` is a working, dependency-free
implementation. Copy it, then change the theme file. Rewriting the shader or scroll
logic is the main way this style goes wrong.

## Workflow

1. **Copy** `assets/template/` into the user's project.
2. **Find the journey axis.** One measurable thing that changes from first to last
   chapter and fits the topic. This is the idea that makes the page feel designed.

   | Topic | Axis (HUD) | Scenes follow it |
   |---|---|---|
   | nature, wellness, food | time of day | dawn → noon → dusk → night → dawn |
   | ocean, science | depth in metres | bright → dim → black → seafloor |
   | space, aviation | altitude | ground → cloud → stratosphere → orbit |
   | heritage, history | year | warm archive → present → future grid |
   | process, manufacturing | step or temperature | raw → worked → finished |

3. **Write 4–6 chapters** into `theme.js` (rules below). Field reference and design
   tokens: `references/design-spec.md`.
4. **Choose a depth level** (it can differ per chapter):

   | Level | Needs | Theme field |
   |---|---|---|
   | 2D | nothing | `scene` only |
   | 2.5D (default when you can make images) | an image generator | `layers: [background, midground, foreground]` |
   | 3D flight (use for the hero) | Blender | `layers: ['flight.webm'], scrub: true, poster` |

   For 2.5D, follow `references/asset-prompts.md`. For 3D, follow `references/blender-3d.md`.
   If you have neither tool, ship 2D and tell the user what they could add. Never
   present procedural 2D as 3D.
5. **Verify** with the checklist below, using screenshots if you can take them.

## Content rules

- Titles: 2–3 lines, 1–2 words each (Chinese: 2–4 characters per line). Longest line
  at most 11 Latin characters, or it overflows on phones.
- Body: one paragraph, 15–45 English words or 30–60 Chinese characters.
- Chapter order: promise → why it matters → how it works → what is new → what comes next.
- The hero body is a three-line tagline with `\n` breaks.
- Use the user's real facts. Never invent statistics, customers or awards; mark any
  placeholder copy as placeholder.

## Design rules

- One accent color, used only for titles, the square bullet, corner brackets and
  transition edges. Everything else is off-white or the scene itself.
- Scenes are muted and low-saturation so the accent stays the brightest thing.
- Alternate `layout` between neighbours (`left` / `center` / `right` / `stack`).
- Mix transitions: mostly `cells`, with one `occlude` and one `fade`. When the journey is a
  physical movement, use `sand` (storm), `rise` (upward) or `dive` (into) where they fit it.
- No cards, rounded boxes, drop-shadow panels, gradient text or nav menus.
- Leave at least half of each screen free of text.

## Run

```bash
cd <copied-template> && python -m http.server 8000
```

`index.html` also opens directly from disk, but `layers` files need the server.
`?theme=desert` and `?theme=forest` (2.5D + 3D) and `?theme=tea` (2D) load other themes. `?p=2` freezes on chapter index 2 and `?p=2.84`
freezes mid-transition, for screenshots.

## Checklist

- [ ] Every chapter at `?p=0 … ?p=N-1`: title fully visible, body readable on its background
- [ ] One mid-transition frame (`?p=0.84`) looks intentional, not blank
- [ ] 390×844 viewport: no clipped or overlapping text
- [ ] Cutout layers: no halo or key-color fringe, nothing floating unattached, no cut edge visible while moving
- [ ] Title contrast at least 3:1 and body 4.5:1 on every chapter
- [ ] Scroll, touch and arrow/PageDown keys all move between chapters
- [ ] With reduced motion enabled, the page becomes a normal scrolling document
- [ ] No console errors
- [ ] All images, video, fonts and copy are the user's own or licensed

## Common mistakes

- Putting text inside the canvas. Keep it in the DOM so it stays selectable and accessible.
- Bright, saturated backgrounds that fight the accent color.
- Long titles shrunk to fit. Shorten the words instead.
- Animals or people built from primitive shapes. They look like toys; use photoreal
  cutouts on upright planes (see `references/blender-3d.md`) and check one still first.
- Copying a reference site's name, wording or imagery. Borrow the structure only.
