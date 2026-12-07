---
name: reference-style-match
description: Give one of Mihai's images the look of a reference image (grade, contrast, saturation, grain, vignette, softness, local light) with non-destructive adjustment layers, masks and filters in Photoshop or a Lightroom preset.
---

# Reference style match (PSMCP)

Mihai shares a reference (render, photo, magazine shot, mood image) and wants one of his images to look
like it. Match it with **adjustment layers, masks and smart filters only**, never by painting pixels,
and show what it will look like before touching his file. Plain language; lead with the result.

## 1. Read first

Repo `vmihai2009-jpg/PSMCP`: `REFERENCE-MATCHING.md` (the workflow, the analyser, the layers, the
limits), then `PHOTOSHOP-LESSONS.md` or `LIGHTROOM-LESSONS.md` (standing rules, helper kit, findings).
They win over this skill where they differ.

## 2. What to ask Mihai for (only what's missing)

- The **reference** image, and the **target** (open Photoshop document, file path, or Lightroom photo).
- **What to take** from the reference: everything (default), colour only, mood/tone only, grain and
  vignette, the sky treatment, the light... and **how strong** ("subtle" = about 60 %).
- An **option name** for the new group (default: the reference's name, e.g. `Dusk mood`).
If the reference shows very different content (night vs day, forest vs white facade), say that a full
match will over-tint and propose matching comparable crops or the colour only.

## 3. Steps

1. **Read the reference in words** first: contrast, black and white points (matte? filmic?), colour in
   shadows / midtones / highlights, saturation by colour, vignette, grain, softness, and any local
   treatments (graded sky, glowing windows, darker foreground). The analyser's `report.md` gives the numbers.
2. **Export copies** (target via `Export-PsView`, never the original file) and run
   `python3 reference/match_reference.py REF TARGET --out OUT --name "<option>" [--strength 0.x]`.
3. **Show the preview** (`OUT/preview.png`: target | simulated | reference) and the plan as a short
   numbered list of layers, each with what it does. Adjust per Mihai's answer (drop layers, change strength).
4. **Build it in Photoshop:** run `OUT/apply.jsx` over COM. It makes one group `<option> - match DD.MM`
   at the top of the stack with named layers, bottom to top:
   `Vignette` (Curves + soft elliptical mask) → `Tone` (Curves, Luminosity) → `Colour` (RGB Curves, Color)
   → `Saturation` (Hue/Sat by range) → `Grain` (grey Overlay + Add Noise). One Undo removes it all.
   Lightroom: import `OUT/preset.xmp`, apply it to a **named virtual copy** in the TEST catalog
   (or load it in Camera Raw as a smart filter in Photoshop).
5. **Local looks with masks** (one named layer each, copies of the global layers or new ones):
   sky (Select > Sky / Color Range), building (Select > Subject or a copy of Mihai's mask), ground
   (bottom gradient), glass (Color Range), light pools and glow (radial gradient). Measure a region's
   look by running the analyser on matching crops (sky vs sky).
6. **Texture and focus** as smart filters on a smart-object copy (named layer): Gaussian Blur or Glow for
   softness, Smart Sharpen for crispness, Camera Raw Clarity / Texture / Dehaze for local contrast,
   Lens Blur / Field Blur with a depth mask for shallow depth of field, Add Noise for grain.
7. **Look before reporting:** export the result, run the analyser with the result as target (little
   left to change = matched), check 1x and zoomed crops of sky, glass, shadows, foliage, skin for
   banding, clipped highlights, colour casts on whites. Report with the side-by-side image.

## 4. Rules (Mihai's, always)

New group per option named with the date; one change one named layer; redo by replacing; nothing below
the group touched; never save or export over a file without his go-ahead; hide (never delete) a clashing
layer of his and say so. Add each new finding to the lessons tables in the same commit, and push/merge
in PSMCP (allowed at will).
