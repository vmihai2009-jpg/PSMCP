# Matching a reference image's look

How Claude takes a reference image (a render, a photo, a magazine shot, a mood image) and gives one of
Mihai's images the same look, using only non-destructive adjustment layers, masks and filters in Photoshop,
or a preset / virtual copy in Lightroom Classic. Started 2026-12-07. Read `PHOTOSHOP-LESSONS.md` (or
`LIGHTROOM-LESSONS.md`) as well: the standing rules there apply here too. New findings go in their
section 5 / 6 tables, in the same commit ("teach the repo").

## 1. What Mihai gives, what he gets

**Gives:**
- the **reference** (drop it in the chat, or a path on the computer);
- the **target**: the open Photoshop document, or a file / Lightroom photo name;
- optionally **what to take from it** ("just the colour", "the mood but keep my whites clean",
  "the grain and the vignette") and **how far** ("subtle" = about 60 %).
  Without that, Claude matches everything it measures, at full strength, and Mihai dials it back.

**Gets:**
- a short **reading of the reference** in words (contrast, black and white points, colour in shadows /
  midtones / highlights, saturation by colour, vignette, grain, softness);
- a **side-by-side preview** (target | simulated match | reference) before anything is touched;
- in Photoshop, **one new group** at the top of the layer stack, named `<option> - match DD.MM`, with one
  named adjustment layer per change. Turning the group off = the original; lowering a layer's opacity =
  less of that change. Nothing below it is touched, nothing is saved;
- in Lightroom, a **preset** (`preset.xmp`) applied to a **named virtual copy**, never the master
  (once the plugin works; until then the same preset loads in Camera Raw inside Photoshop).

## 2. The steps (what Claude does)

1. **Copy the images, never use the originals.** Export the target's composite as a PNG with the
   helper kit (`Export-PsView`, `photoshop/PSMCP.psm1`; for Lightroom, the plugin's `exportPreview`), and
   stage it plus the reference into the cloud workspace (`device_stage_files`) where Python runs.
2. **Analyse and plan:**
   `python3 reference/match_reference.py REFERENCE TARGET --out OUTDIR --name "<option name>" [--strength 0.8]`
   (numpy + Pillow; measures both images at the same size, 1600 px long side, so grain and blur compare fairly).
   Without TARGET it only describes the reference.
3. **Show Mihai the preview** (`OUTDIR/preview.png`) and the plan in plain words. Agree what to keep.
   Remove layers he doesn't want from `apply.jsx` (or re-run with a lower `--strength`).
4. **Apply in Photoshop:** `$ps.DoJavaScript([IO.File]::ReadAllText('OUTDIR\apply.jsx'))`. It returns
   the group name and the layers it made. One History step, so one Ctrl+Z removes it all.
5. **Masks for local looks** (section 4) by hand-picked selections, added to the layers it made.
6. **Look before reporting:** export the composite, run the analyser again with the result as TARGET
   (the "simulated" column should now be close to zero change), and check 1x and zoomed crops of skies,
   glass, shadows and skin/foliage for banding, clipping and colour shifts.
7. **Teach the repo:** add what worked, or what didn't, to the lessons tables.

## 3. The layers it builds (bottom to top)

| # | Layer | Photoshop | Lightroom / Camera Raw equivalent | What it matches |
|---|---|---|---|---|
| 1 | `Vignette - match reference` | Curves (pulled down) with a soft elliptical mask | Post-crop vignette | Darker corners. Done first so the tone match above sees them. |
| 2 | `Tone - match reference contrast` | Curves, composite channel, **Luminosity** blend | Point curve | Black point (lifted = matte), white point (held = filmic), contrast, brightness. |
| 3 | `Colour - match reference grade` | Curves, red/green/blue channels, **Color** blend | Per-channel point curves | The grade: e.g. teal shadows / warm highlights, warm or cool overall. Color mode means it can't change the tones from layer 2. |
| 4 | `Saturation - match reference by colour` | Hue/Saturation, per range (reds...magentas) | HSL panel | Muted greens, richer blues, small hue shifts. |
| 5 | `Grain - match reference` | 50 % grey layer, **Overlay**, Add Noise (monochrome, Gaussian) | Grain | Film / print grain. |
| - | (advice only) | Smart filter on a smart-object copy: Gaussian Blur, Smart Sharpen, Camera Raw Clarity / Texture / Dehaze | Same sliders | Softness, crispness, local contrast. Needs a pixel copy, so it's offered, not done automatically. |

How the curves are found: the analyser matches the **distribution** of tones (and of each colour channel)
in the target to the reference (histogram / quantile matching), smooths it, and reads it off as 9 curve
points (inputs 0, 32 ... 224, 255). It then simulates the Photoshop maths (Curves, Luminosity and Color
blend modes) to plan the next layer on the result of the one below, and reports how close the simulation
gets in a table (reference / target / simulated).

## 4. Masks and local looks

The analyser plans **global** layers. References often grade parts differently; do those with masks on
copies of the layers above (one named layer per change, e.g. `Sky - cooler (match ref)`):
- **Sky:** Select > Sky, or a luminance + blue range (Select > Color Range). Typical: cooler, less
  saturated, slightly darker sky than the building.
- **Building / subject:** Select > Subject, or Mihai's own masks if the file has them (copy them, don't
  edit them). Typical: lift the facade, warm the brick.
- **Ground / foreground:** a linear gradient mask from the bottom ("graduated filter").
- **Glass:** Color Range on the glazing; references often have deeper, bluer glass with brighter reflections.
- **Light falloff / god rays / glow:** Curves masked by a radial gradient at the light source.
To measure one region's look, crop the same region (sky only, facade only) from both images and run the
analyser on the crops; use those curves on the masked layer.

## 5. Limits (say them to Mihai when they apply)

- **Different content skews the match.** Histogram matching assumes the two images have similar amounts
  of sky, shadow and colour. A night reference on a daytime facade, or a forest reference on a white
  building, will over-darken or over-tint. Then use `--strength 0.5-0.7`, match on comparable crops
  (sky to sky), or take only the grade (layer 3) and set the tone by eye.
- **Vignette** is measured as corner vs centre brightness; a dark subject in the reference's corners
  looks like vignette. Check by eye.
- **Grain:** the Add Noise amount is a starting value; measure the result and adjust (record the ratio
  in the lessons once it's known).
- **Lightroom preset:** Lightroom has no blend modes, so its curves are direct per-channel matches, its
  HSL ranges (8) differ from Photoshop's (6), and its slider strengths are not the same as Photoshop's.
  Treat the preset as a close starting point and check it on the virtual copy.
- Built and tested on synthetic images in the cloud on 2026-12-07; **not yet run in Photoshop or
  Lightroom**. The first real run should confirm the Action Manager calls in `reference/match-layers.jsx`
  and the preset import, and record the result in the lessons.

## 6. Files

| File | What it is |
|---|---|
| `reference/match_reference.py` | Measures the reference (and target), plans the layers, simulates them, writes the outputs below. |
| `reference/match-layers.jsx` | Photoshop library that builds the group and its layers (Curves, Hue/Sat, vignette, grain) via Action Manager. |
| `OUTDIR/report.md` | Plain-language reading of the look and the plan. |
| `OUTDIR/plan.json` | Every measurement and every layer's numbers. |
| `OUTDIR/apply.jsx` | The library plus this plan: run it in Photoshop. |
| `OUTDIR/preset.xmp` | Camera Raw / Lightroom Classic preset with the same look. |
| `OUTDIR/preview.png` | Target, simulated match, reference. |
