# Photo audit ("how cool is this pic?")

Mihai's request (2026-12-08): when he asks, audit a photo, say how cool it is and why, then come
with a better edit idea that suits the type of photo, drawn from good precedents. Use it whenever he
says "audit", "analyse", "how cool is it", "what would make this better", or names a photo without a look.

## Steps

1. **Look and measure.** Export an sRGB overview (`PSMCP.exportView`, scale 0.25) and 2-3 crops of
   the subject. Run `photoshop/audit.jsx` with `psmcp-mac.sh`: brightness (mean, median, 2nd/98th
   percentile, clipped black/white %), contrast (p98 - p2), colour cast (Lab a/b means) and
   colourfulness (mean |a|+|b|). It measures the visible composite: hide option groups first to audit
   the original, or leave them on to audit an edit. Rough guide: contrast < 150 flat, 180-230 punchy;
   colourfulness ~8 muted, ~20 punchy, 30+ neon/graphic.
2. **Name the photo type** (table below). The type decides what kind of edit can work.
3. **Score it out of 10** on six points, one line each, plain words:
   moment/energy, subject and faces, composition (layers, crop, leading lines), light (flash, mixed,
   available), colour, technical (noise, blur, sharpness where it matters). Total = the "cool" score.
   Say the one thing that makes it cool and the one thing that holds it back most.
4. **Precedents.** Pick 2-3 directions from the table for that type. Run one web search for current
   examples if the type isn't covered or the trend may have moved. Name the photographer or style as
   inspiration only: never copy a specific photo.
5. **Recommend one direction** (and a crop if it helps), with the layer recipe in one line each.
   Then build the recommended one straight away as a new option group (`<Direction> - dd.mm`), unless
   he said "audit only". Before/after preview plus face crops, as usual.
6. Log the audit (photo, type, score, chosen direction, his reaction) as a row in
   `PHOTOSHOP-LESSONS.md`. His reactions teach what he finds cool.

## Photo types and precedent directions

| Type | How to spot it | Directions (precedent, what to borrow) | Recipe in the lessons |
|---|---|---|---|
| Direct-flash candid, 2-4 people close | Hard flash on faces, dark falloff behind | Indie-sleaze flash (2000s party blogs): hot contrast, slight green-teal shadows, grain. Juergen Teller: raw flash, natural colour, no polish. Nan Goldin: saturated warm skin, deep shadow colour | `Rave flash - 08.12` (DSCF6904); `Party edit - 08.12` (DSCF6920) |
| Crowd / dance floor, motion | Many bodies, arms up, blur already | 90s UK rave photos: drag-shutter trails, colour gel smear. Wolfgang Tillmans club pictures: soft, intimate, true colour, grain | Drag shutter (Spin 7, Lighten); strobe zoom (Radial Zoom 50, low-res route) |
| DJ / performer | One person at decks, stage light | Club poster: gradient map, posterize, bloom. Cinematic: teal/orange split, halation on highlights (CineStill 800T look) | `Rave poster`, `Next level` (halation) |
| Neon / available light | Coloured club light, no flash | Wong Kar-wai / Christopher Doyle: step-printed smear, saturated greens and reds. Neon monochrome: one hue, crushed blacks | Neon rave gradient map (DSCF7031) |
| Single portrait, close | One face fills the frame | Hard flash beauty (high key, glossy). Black and white with grain, deep blacks (club zine) | B&W: gradient map black-white + grain (not yet in lessons) |
| Graphic / poster use | He asks for a poster or flyer | 90s rave flyer: duotone/gradient map, posterize, halftone or stipple grain, bold vignette | `Rave poster - 08.12`, dark red / blue posters |

## How to report

Lead with the score and one sentence ("7/10: great moment, flat colour"). Then the six lines, the
direction you recommend and why, and what you built. Under 150 words.
