# Prompts for chapter imagery

## 2.5D layers

Per chapter, plan one camera, then generate:

1. `scene` — opaque background, 16:9, with the text area left calm.
2. `mid` — cutout of one grounded subject, attached to the bottom or a side edge.
3. `near` — cutout framing the outer edges only, centre empty.

Give the generator the scene as a reference for each cutout and ask it to match
light, color temperature, haze, camera height and scale. Ask for a transparent
background; if the tool cannot, generate on flat `#FF00FF`, key it out with a script
and check the alpha and fringes. Composite the three and look before shipping.
Export 2560×1440 WebP (about quality 86).

Any generator works. With a Gemini API key, the Apache-2.0
[nano-banana-parallax](https://github.com/google-gemini/demolab) skill automates
generation and alpha cleanup (not bundled here). An app subscription is not an API key.

Use with any image or video generator. Fill the brackets. Generate all chapters with
the same style sentence so they read as one journey.

**Style sentence (repeat in every prompt)**

> Cinematic matte painting, muted low-saturation palette, soft volumetric haze,
> deep shadows, wide 16:9, no text, no logos, no people looking at camera.

**Image**

> [SUBJECT at this point of the journey], [TIME / DEPTH / ERA lighting].
> Calm empty area on the [left | right] third for a headline. STYLE SENTENCE.

Match the empty area to the chapter's `layout`: `left` and `stack` need a calm left
side, `right` needs a calm right side, `hero` and `center` need a calm upper middle.

**Video (image to video)**

> Very slow forward dolly, subtle drift of haze and foliage, locked horizon,
> no cuts, no camera shake, 5 seconds.

**Export**: images 2400px wide WebP; videos 1080p, no audio, under 6 MB each.
Keep a record of which tool made each file and check its licence before publishing.
