# 3D flight chapter with Blender

A scroll-scrubbed render gives a real 3D camera move with no 3D engine in the page.

```bash
blender -b --factory-startup -P scripts/valley_flight.py -- --out frames --still 30   # check the look first
blender -b --factory-startup -P scripts/valley_flight.py -- --out frames --frames 96
ffmpeg -framerate 24 -i frames/%04d.png -c:v libvpx-vp9 -g 1 -b:v 0 -crf 38 -an flight.webm
```

If `blender` is not on PATH, use the full path to the executable. Tested with Blender
5.3; a 96-frame 720p render takes minutes on a recent GPU and much longer on CPU.

Then in the theme:

```js
{ layers: ['img/flight.webm'], scrub: true, poster: 'img/still.webp' }
```

You may add a cutout as a second layer for foreground foliage.

## Desert shots

`dune_flight.py` renders three chapters of one place: `dawn` (sun, caravan), `night`
(star trails) and `grid` (survey lines). Give each shot its own output folder.

```bash
blender -b --factory-startup -P scripts/dune_flight.py -- --shot dawn --out frames/dawn --still 30
blender -b --factory-startup -P scripts/dune_flight.py -- --shot dawn --out frames/dawn
ffmpeg -framerate 24 -i frames/dawn/%04d.png -c:v libvpx-vp9 -g 1 -b:v 0 -crf 36 -an dawn.webm
```

The camels are photographic cutouts in `scripts/sprites/` (transparent PNG, side view,
hooves on the bottom edge), standing as upright planes on the dune. Use the same trick for
animals or people: figures built from primitive shapes look like toys.

It renders 2560x1440 by default so it stays sharp on large screens; pass `--width 1280`
for quick tests.

## Rules

- Render one still and look at it before rendering the sequence.
- Keep the camera moving one way, slowly. Scroll is the playhead, in both directions.
- Leave calm sky or haze where the title goes.
- `-g 1` (every frame a keyframe) is required for smooth scrubbing.
- Keep each file as small as the look allows: about 6 MB at 720p, more at 1440p.

## Other subjects

`valley_flight.py` makes a river valley. Change `MESAS`, the colors, `FOG` and the
camera path for another landscape. For a different subject (city, seabed, product),
write a new script with the same outline: build geometry from code, haze in the
materials, one tracked camera, Cycles with denoising.
