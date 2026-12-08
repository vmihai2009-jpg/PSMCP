# Photoshop lessons (not Revit)

This folder is only about Photoshop. Nothing here applies to the Revit add-ins (BGMCP hub, Survey to Revit);
their lessons are in `docs/FACADE-LESSONS.md`, `docs/SHEET-LESSONS.md` and Survey to Revit's `docs/LESSONS.md`.

How Claude edits Barr Gazetas presentation images (facade options, entrance and reception views) in Photoshop,
and every mistake made so far with the rule that prevents it. Written 2026-12-02 after the Mount Row options
(brick option "call 02.12"), Swallow Place Entrance1/Entrance2 and Reception Min sessions.
Add a row to section 5 in the same commit as any new finding (the "teach the repo" rule).

## 1. Standing rules (Mihai's)

1. **Every change goes in a new option set.** Make a new layer group named after the option and the date
   (e.g. `Brick - call 02.12 (no transoms, thin frames, brick to frame)`), copy the layers you change into it and
   hide the originals. Never paint on the original layers or groups.
2. **One change, one named layer.** Each fix is its own layer named for what it does ("Outer jambs - brick to
   frame", "Bay 1 window - panes equalised"). Replace a layer when you redo it; don't stack attempts.
3. **Never save without a go-ahead.** Leave the PSD unsaved. A .jfif/.png source must be saved as .psd to keep
   layers - say so; never overwrite the original JPEG/PNG.
4. **Don't touch the user's own layers.** If a layer you didn't make (e.g. "Remove tool edits") clashes with your
   work, hide it and say so; never delete it.
5. **Look before you report.** Export the composite and look at zoomed crops of every changed area before saying
   it is done (section 3).

## 2. How to drive Photoshop

**Start with the helper kit** in `photoshop/` (added 2026-12-07, not yet run on Mihai's machine: the first
session that uses it tests each function on a scratch copy and fixes or notes what fails here):
`Import-Module <repo>\photoshop\PSMCP.psm1 -Force`, then `Get-PsState` (whole stack in one call),
`Export-PsView -Rect l,t,r,b -Scale 3` (cropped/zoomed check view), `Read-PsImage` (fast pixels),
`New-PsOption` (rule 1), `Add-PsPatch` (pixel pipeline step 4) and `Invoke-Psmcp -Body '...'` for anything else.
The raw steps below are what the kit does; use them only for what it doesn't cover.

### On a Mac (Mihai's MacBook Pro, Photoshop 2027, tested 2026-12-08)

No COM on macOS, and the PowerShell module doesn't run there. What works:
- `osascript -e 'tell application id "com.adobe.Photoshop" to do javascript file (POSIX file "/path/step.jsx")'`.
  Use the bundle id, not the app name: two versions (2026 and 2027) are installed and the id picks the running one.
- `photoshop/psmcp-mac.sh step.jsx` wraps that: loads `psmcp.jsx`, runs the step body inside `PSMCP.call`, returns JSON.
  `PSMCP.step`, `PSMCP.layers`, `PSMCP.exportView` all work unchanged on the Mac.
- No numpy / Pillow in the Mac's python3, so `reference/match_reference.py` can't run there as is; use `sips`
  for image conversion, or run the analyser in the cloud workspace.
- Files sent from Lightroom ("Edit in Photoshop") open from `TemporaryEdits` or a `/private/var/folders/...` temp
  path: never save there without asking where it should go.

### Speed rules (from comparing PSMCP with other Photoshop MCP projects, 2026-12-07)

- **One round trip per step.** Put a whole step (find layers, change, return names and bounds) in one
  `DoJavaScript` call that returns JSON, not one call per property.
- **One Undo per named change.** Wrap a change in `PSMCP.step(label, fn)` (`suspendHistory`): Mihai can undo it in
  one go, and it's faster than writing many history states.
- **List layers with Action Manager** (`executeActionGet` by index, as `PSMCP.layers()` does), not by looping over
  the DOM: much faster on big stacks.
- **Export only what you look at.** Crop to the changed area before flattening, and save PNGs uncompressed
  (`compression = 0`) for measuring. Whole-image compressed exports are the slowest step in a check.
- **Never use `GetPixel`/`SetPixel` in loops.** Load the PNG once with `LockBits` (`Psmcp.Img`): roughly 50-100x faster.
- **Compile C# once.** `PsmcpPixels.cs` is compiled to a cached DLL named by its hash; put new pixel code in that
  file (C# 5 syntax) instead of a fresh `Add-Type` class per run.

- COM from PowerShell: `$ps = New-Object -ComObject Photoshop.Application; $ps.DoJavaScript($js)`. The last
  expression of the script is the return value - return layer names and bounds to confirm what happened.
- Start every script with `app.displayDialogs = DialogModes.NO; app.preferences.rulerUnits = Units.PIXELS;`
- Find layers by name: `d.layerSets.getByName('...').artLayers.getByName('...')`. List the stack (name, blend
  mode, visible, opacity, bounds) before editing; children of a hidden group report `visible=false`.
- Action Manager (`executeAction` with `charIDToTypeID`/`stringIDToTypeID`) for what the DOM lacks:
  - select a layer mask: `slct` on `Chnl` ref `Msk `; fill it with `Fl  ` using `FlCn` `Wht `/`Blck`;
  - `Mk  ` a mask fails ("not available") if the layer already has one - check `hasUserMask` with
    `executeActionGet` first;
  - Hue/Saturation adjustment layer: `Mk  ` `AdjL`, type `HStr`, `Adjs` list with a `Hst2` entry (`H   `,
    `Strt`, `Lght`);
  - content-aware fill: `Fl  ` `Usng` = `contentAware`, `contentAwareColorAdaptationFill` true.

### The pixel pipeline that works

For anything precise (frames, brick, reveals) don't paint in Photoshop; compute the pixels:
1. **Export the composite:** `var x = d.duplicate('x', false); x.flatten(); x.saveAs(File, new PNGSaveOptions(), true);
   x.close(SaveOptions.DONOTSAVECHANGES)`. Use a non-merged duplicate + flatten: `duplicate(name, true)` (merged)
   drops alpha channels.
2. **Measure** with System.Drawing (`GetPixel`) on the PNG: column means over a band of rows find frames, piers,
   seams and panel edges far more reliably than single rows (a single row once put a frame 8 px off).
3. **Build the patch** in C# (`Add-Type -ReferencedAssemblies System.Drawing`) into a transparent 32bpp PNG.
4. **Place it:** `app.open(png)`, `selectAll`, `copy`, `close`, set `d.activeLayer` to the layer it goes above,
   `d.paste()`, then `translate(targetLeft - bounds[0], targetTop - bounds[1])`. Paste trims transparent margins,
   so always translate by the pasted layer's actual bounds, not the PNG's origin.
5. **Export again and look** (section 3).

`Add-Type` traps: warnings are errors (no unused variables), and a type can't be redefined in the same
PowerShell session. Shared code goes in `photoshop/PsmcpPixels.cs` (compiled once, cached by hash); one-off
classes for a single job still need a new name per run (`Jb1`, `Jb2`...).

## 3. Checking a result

- Crop the changed area at 2-4x with nearest-neighbour (`InterpolationMode='NearestNeighbor'`) and look at it,
  plus one 1x crop of the whole elevation for how it reads at presentation scale.
- Check the seams: column means across the join; a light or dark single column is a visible line.
- Compare with the same feature on a bay you didn't touch (frames, jamb panels, reveal tone).

## 4. Methods that worked

| Job | Method |
|---|---|
| Remove an old frame / mullion in glass | Mirror-fill the glass from beside it, with a 4 px margin so the old frame's anti-aliased edge isn't copied (no light seam). Content-aware fill also works but damages nearby lettering: restore letter pixels (colour test, dilated) from the original afterwards. |
| Consistent frame profile on all bays | Use the thinnest bay as the template; copy its frame columns (same rows) to every other bay, then mirror-fill the glass where the old frame was wider. |
| Equal panes on a bay that drifted | Rebuild the bay on the template bay's geometry centred on its own mullion: copy template frame columns, keep its own mullion, resample its own glass horizontally into the new pane widths (no repeated reflections). |
| Brick running seamlessly to a frame ("coined up to the frame") | Continue the adjacent brick: mirror about the joint for the first 8 px (pixel-seamless), crossfade to a translated copy further in (no visible symmetry). Never mirror across a column that contains a seam or highlight - the line gets doubled. Source from the brick's interior, not its edge columns. |
| Head shadow continuing over new brick | Fit the existing shadow edge as a line (per floor), extend it; above the line copy the darkest column's vertical profile shifted to the new edge depth; below it the brick. |
| Brick courses angled / curved | Track course displacement column to column with small chained shifts (correlation, +/-1 px per 3 px step, so the 6-11 px course period can't alias), smooth it, then resample rows to remove a curve or apply one straight slope. Keep the head shadow band unshifted. |
| Reveal (jamb) brick tone | Recessed jamb panels are darker than the front brick (Mount Row: about RGB 163/114/91 vs 190/138/114). Match per-channel mean and standard deviation to a jamb panel of another bay; keep the texture. |
| Pushing a door/window back | Scale the assembly about the vanishing point (eye level from the perspective lines), add a reveal (base grey with blotch and grain, inset 3 px to keep the ink outline) and a recess floor. |
| Extending a column | Rebuild the side face from the layer behind (it must stay connected to the wall), per-row mean colour plus the image's own grain tiled from a flat area (sd of the grain should match the original, ~2.7 not 4+). Trim the layer mask to the column outline. |
| Arches | Fit a circle (or polynomial) to edge points measured on the image, then build reveal and frame from the fit. |
| Poster look: dark red, painterly, "grainy gradient" (DJ photo DSCF6828, 2026-12-08) | Group `Poster - dark red 08.12`, bottom to top: smart-object copy with Median 3 + Surface Blur 12/20 as smart filters (kills the camera noise, leaves painterly blotches); Curves lift `0,0 25,42 70,118 140,190 255,255` (a blue/purple photo is dark in luminance, so lift before mapping); Posterize 7 at 55 %; Gradient Map `#06081A 0, #101020 20, #540C14 40, #B01E22 62, #DE3E38 85, #F0685A 100` (navy-black shadows, saturated red, no cream: v2 after seeing the references); radial gradient fill (red `#E84A40` to `#8C141A`, 260 % scale, 65 %) masked to the bright wall + a feathered rectangle kept off the laptop and edges; linear navy `#0E142E` gradient fill from the top left (-35 deg, fades out by 55 %, 85 %); 50 % grey Overlay grain (Add Noise 9 % mono + Blur 0.5, 100 %: fine stipple like the reference); vignette = empty solid-colour layer at fill 0 with Inner Glow (multiply, near-black, 75 %, 250 px). |
| Poster look: 90s rave x grainy gradient, on top of Mihai's own look (DJ photo DSCF6931-2, 2026-12-08) | Group `Rave poster - 08.12` on top, his layers left on underneath. Bottom to top: stamp of his current look (`mergeVisible` with `Dplc`), Median 3 + Surface Blur 10/20; `Glow - strobe bloom` (copy, Gaussian 60, Screen 30 %); Curves `0,0 20,32 64,92 140,172 255,255`; Posterize 8 at 14 %; Gradient Map in ProPhoto `[13,12,22] 0, [30,19,46] 14, [87,37,34] 34, [134,55,42] 55, [185,86,75] 76, [235,222,197] 100` (= sRGB navy, violet, crimson, hot pink-red, cream); teal-mint gradient fill `[119,177,147]` from the top right (angle 225, fades out by 60 %, Screen 45 %); `Chromatic split` = stamp with channel restriction R only (`channelRestrictions` list), moved 12,4 px; grey Overlay grain (Add Noise 9 % mono + Blur 0.6); vignette = feathered (700 px) inverted ellipse filled near-black, Multiply 40 %. Mean 62 vs his 61. |
| "Next level" on Mihai's own look, keeping his colours and bloom (DSCF6930, 2026-12-08) | Group `Next level - 08.12`: stamp of his look (Median 2 + Surface Blur 6/15); `Strobe zoom` = copy, Radial Blur zoom 22 (good), mask hides a feathered (500 px) ellipse over the DJ and faces, 65 %; `Halation` = copy, Levels 150-255, Gaussian 90, filled red `[170,40,35]` in Multiply mode (whites turn red, black stays), Screen 55 %. No gradient map: he liked his own colours. |
| Match a reference image's look (grade, contrast, grain, vignette) | `REFERENCE-MATCHING.md`: `reference/match_reference.py` plans one group of named adjustment layers (vignette, tone Curves in Luminosity, colour Curves in Color, Hue/Sat by range, grain on grey Overlay), previews it, and writes `apply.jsx`. Not yet run in Photoshop (2026-12-07). |

## 5. Mistakes and rules

| Seen | Cause | Rule | State |
|---|---|---|---|
| Patch landed several px off | Translated by the PNG origin while paste had trimmed transparent rows | Translate by the pasted layer's bounds (section 2.4) | fixed |
| Alpha channel missing in export | Merged duplicate drops channels | Non-merged duplicate + flatten | fixed |
| `Mk` mask "not available" | Layer already had a mask | Check `hasUserMask`; fill the existing mask | fixed |
| Light lines along new frames | Mirror-fill copied the old frame's edge | 4 px margin | fixed |
| Column side face "very grainy" | Added random noise too strong | Use the image's own grain residual, matched sd | fixed |
| Brick returns read as flat grey stripes, "weird grey bit" | Foreshortened return strip, wrong tone and a visible joint | Mihai wants brick seamless to the frame on the outer bays; delete the strip, continue the pier brick | fixed |
| Window panes unequal after brick ran to the frame | Brick fill took width from the outer pane | Re-fit the window to the template bay's geometry (equal panes) | fixed |
| "Vertical colour thingy" next to a window | Mirroring across a jamb panel + seam doubled the seam and kept a separate panel | Measure the panel and seam with column means; source brick from the pier interior; blend the joint | fixed |
| New jamb brick looked like the front brick | Copied from the pier without changing tone | Jamb/reveal brick takes the darker reveal tone (mean/sd match to another bay's jamb) | fixed |
| Courses "don't look angled", shadow "looks weird" | Slope too subtle (~8 px over 210 px); flat shadow band against sloping courses | Make the angle clearly visible (~16 px) and run the shadow edge parallel to the courses | fixed |
| Bottom rows smeared | Resampling pulled sill pixels into the brick | Clamp source rows to the brick panel (stop 2-3 rows above the sill) | fixed |
| Rebuilt area hidden under a user layer | User had added "Remove tool edits" on top | List layers before placing; hide (never delete) the user's layer and say so | rule |
| Measuring and checks slow | `GetPixel` per pixel, a fresh `Add-Type` compile per run, whole-image compressed PNG exports | Use the helper kit: `Read-PsImage` (LockBits), cached DLL, `Export-PsView -Rect` uncompressed | rule (untested) |
| Patch placement needed manual margin maths | Paste trims transparent margins | `Add-PsPatch` measures the PNG's content offset itself; pass where the PNG's top-left corner goes | rule (untested) |
| Reference match planned the vignette after the tone curve and came out too dark (synthetic test, 2026-12-07) | The tone match already copied the reference's darker corners into the global curve, then the vignette darkened again | Vignette layer goes at the bottom of the match group; tone and colour are matched on top of it | fixed |
| Histogram matching overfits when reference and target show different things (sky turned teal in the test) | Quantile matching assumes similar content | Use `--strength 0.5-0.7`, match comparable crops (sky to sky), or take only the colour layer | rule |
| `match-layers.jsx` failed to load: "Invalid enumeration value" (first real run, 2026-12-08) | Used `BlendMode.COLOR`; the DOM name is `BlendMode.COLORBLEND` | Fixed in `reference/match-layers.jsx` | fixed |
| Listing layers stopped with "Error 1200" on a filter layer ("Grain 1") in Photoshop 2027 | `ArtLayer.kind` throws on newer layer types | Use `PSMCP.layers()` (Action Manager), or wrap `.kind` in try | rule |
| New grain and vignette layers landed outside the option group | `d.artLayers.add()` adds at document level; the next layer was then made above it | After making a layer, `move(group, PLACEATBEGINNING)`; check depth in `PSMCP.layers()` | fixed |
| Gradient map turned the people almost black | Purple/blue light has low luminance; the map reads luminance | Lift the curve under the map first (shadows up ~+15, mids +45) | fixed |
| Radial glow made a "sun" hotspot, then a hazy rectangle over the laptop | Gradient scale too small (110 %), then the rectangle mask reached the edges | Scale ~260 %, keep the feathered mask well inside the surface it lights, check the edges in a crop | fixed |
| Reference images from the chat weren't on the Mac | Chat attachments don't reach the device session | Ask Mihai to drop references in `~/Documents/Claude Stuff` (or give a path) before matching | rule |
| First poster pass read as maroon and cream; references (grainy navy-teal gradient, red painterly landscape) have navy-black shadows, saturated scarlet and fine stipple grain | Worked from a description before the references arrived | Look at the reference images themselves before choosing colours; map shadows to navy, not maroon | fixed |
| v2 "so dark" (mean level 32 vs original 47) | The gradient map put its bottom 40 % at near-black navy, and red has low luminance | Measure mean brightness with each layer off (duplicate, flatten, histogram) to find the culprit; keep the result near the original (v3 map `#0C0E20 0, #1E1834 12, #76141C 28, #C82628 50, #EC4C40 75, #FA8874 100` and curve `0,0 20,48 60,128 130,200 255,255` gives 48) | fixed |
| Previews looked orange while Mihai saw red in Photoshop (2026-12-08) | The document is ProPhoto RGB (sent from Lightroom); the exported PNG had no profile, so its numbers were read as sRGB, which looks orange and flat. Every colour judged from those previews was off | `PSMCP.exportView` now converts the throwaway copy to sRGB before saving. Check `colorProfileName` at the start of a session; gradient-map and fill colours are in the document's space (ProPhoto numbers look more saturated than the same sRGB numbers) | fixed |
| Red came out hot pink in Photoshop (2026-12-08) | sRGB colour numbers typed into a ProPhoto document look far more saturated | Pick colours in sRGB, then convert them to the document profile: a 1 px-per-colour sRGB scratch doc, `convertProfile`, read back with colour samplers. v4 poster map in ProPhoto: `[12,11,18] 0, [22,21,34] 12, [65,29,19] 28, [131,58,33] 50, [158,79,49] 75, [174,106,77] 100` (= sRGB navy-black to scarlet) | fixed |
| Mihai chose the first preview's look ("I want this"), which was ProPhoto numbers shown as sRGB | That preview was mis-profiled, so to rebuild what he saw: treat the old numbers as sRGB and convert them to ProPhoto | v5 map in ProPhoto `[9,5,7] 0, [32,15,12] 14, [86,37,23] 36, [149,79,49] 60, [212,189,159] 86, [240,233,217] 100`; glow `[225,208,179] > [164,98,64] > [94,42,26]` | fixed |
| Faces lost detail in the poster look | Median + Surface Blur and Posterize flatten small features | Faces keep detail: Posterize mask black on feathered face ellipses; smart-filter mask ~70/255 on the faces (less smoothing) | fixed |
| Group was in Screen mode and the original was showing when I came back | Changed in Photoshop between messages (not by a script) | Run `PSMCP.layers()` at the start of every turn; say what was found before changing it back | rule |
| A duplicated group's layers came back named "... copy", so the next step failed with "No such element" | Photoshop's "add copy to duplicated layers" preference | After `duplicate()`, strip a trailing " copy" from every child name before finding layers by name | fixed |
| Blue variant ("like my reference": navy to teal-green grainy gradient) | Same recipe, new group `Poster - blue 08.12` (red group hidden) | ProPhoto map `[12,12,19] 0, [28,26,45] 14, [56,56,87] 36, [89,102,139] 60, [114,147,149] 84, [166,204,170] 100`; glow `[141,190,150] > [101,127,148] > [56,59,94]` (= sRGB navy, steel blue, teal, mint) | rule |
| osascript "Scripting component error (-1750)" on long steps (duplicating a 16-bit smart-object group) | AppleEvent timeout; nothing was changed | `psmcp-mac.sh` wraps the call in `with timeout of 900 seconds`; check the stack, then retry | fixed |
| Scarlet version "lost detail, way too dark" (audit: 39 all on, 59 without the map, 31 without the curve) | Map topped out at mid scarlet, so nothing in the image could be light; Posterize at 55 % and the smoothing flattened texture | Give the map a light top (pale warm pink), move the stops down; add `Detail - High Pass` (smart-object copy of the original, Median 1 + High Pass 8, Overlay 80 %) above the base; Posterize 35 %. Result 47 = original | fixed |
| Faces "speckled" in the scarlet version | Less smoothing on the faces (smart-filter mask grey) let the camera noise back, and High Pass on the raw copy sharpened that noise; turning grain or detail off didn't remove it (checked layer by layer) | Smooth the whole image evenly (filter mask white); take detail from a denoised copy (Median 4 + Surface Blur 8/12, then High Pass 12, Overlay 90 %). The references have one even grain everywhere; only the added grain layer should make grain | fixed |
| DSCF6828.tif closed between steps; its temp file was gone. The work survived only in the export duplicate `psmcp_view` | Not closed by a script (exportView only closes its own duplicate); a step was running when it closed, which left that duplicate open | Before each step check the document is still open; never close a leftover `psmcp_view` without looking at it: it may be the only copy | rule |
| "Too much grain on our faces" | One grain strength everywhere | Mask the grain layer: feathered face ellipses with "hide selection", then `userMaskDensity` 72 % (faces get ~30 % grain, rest full) | fixed |
| In the recovered `psmcp_view` document, filling a mask and renaming a layer failed with "program error" (making a mask and setting mask density worked) | Unknown; that document was left by an interrupted export | Prefer selection-based masks + density over painting; save the recovered document to a real file before more work | rule |
| Grain "way too strong around our faces" while Mihai was viewing the blue group, which still had the old face settings | Fixes went into the scarlet group only; he switches between versions | Apply a fix to every option group it concerns, and check which group is visible before exporting. Face area for lighter grain = head-and-shoulder ellipses (rx 560, ry 680, feather 200), mask density 80 %. Removing a smart-filter mask = `Dlt` on `filterMask` (works where filling it failed) | fixed |
| Mihai: "find the sweet spot, or adjust the mask so the noise isn't outside it" (after I'd smoothed the faces flat and turned grain down over a wide area) | Loose feathered ovals let the less-smoothed layer's noise spill onto hair and background | Separate layer `Faces - detail kept (light smoothing, tight mask)`: smart-object copy of the original, Median 2 + Surface Blur 6/15 (the sweet spot between camera noise and flat), masked by the original's brightness intersected with tight face ovals (rx 215, ry 290), feather 10. Base stays fully smoothed; grain stays even | fixed |
| Filters fail on a layer inside a hidden group ("cannot apply a filter ... hidden layer") | Mihai had another version switched on | Show the group while filtering, then restore every group's visibility exactly as found (record it first) | fixed |
| Renaming a layer failed with "program error" in `psmcp_view` (DOM and Action Manager) | Unknown | Make a named copy instead: `Dplc` with `Nm `, then remove the unnamed one. Intersecting a selection with a channel via `Intr` failed too: store the brightness selection as a temporary channel and use `selection.load(ch, INTERSECT)` | fixed |
| End of the poster session: "it's fine, you lost it a bit" | Judged colours from wrong-profile previews for three rounds; started from a description before looking at the references; kept changing several things per round and let the versions drift apart (a face fix went into one group, the wide grain mask overshot) | For creative work: look at the references first; check `colorProfileName` and preview in sRGB before judging colour; change one thing per round and say which version it's in; when Mihai picks a direction, rebuild exactly that, not a new idea | rule |
| Mihai asked twice to "revert, it was fine before" and I kept tweaking (his messages reached me late) | Read only the newest message per turn | Before each Photoshop step, re-read the thread for newer messages; "revert" means restore, not a new attempt. A whole-document revert is `d.activeHistoryState = d.historyStates[i]` (state 0 is the snapshot made when the document opened/duplicated); long sessions overflow the 50-state history, so take a named snapshot before each round | rule |
| Teal wash showed a hard diagonal band | Posterize sat above the gradient fill and stepped its smooth fade | Posterize goes below the colour map and any gradient wash, never above a gradient | fixed |
| Faces in the rave version had hard tonal islands even with my Posterize at 14 % | They come from Mihai's own Posterize layers inside the stamped copy of his look | When building on a stamp of the user's look, check his stack for Posterize/Threshold first and say which bands are his | rule |
| Stamp layers (chromatic split) go stale when a layer under them changes | A stamp is a frozen copy | After changing anything below a stamp, rebuild the stamp (hide the layers above it while stamping), don't leave the old one | rule |
| Red/cyan print offset turned DSCF6930 into colour speckle on every face | Shifting the red channel 14 px on a grainy photo pulls the grain apart into separate red and cyan dots | Only use the channel-offset effect on clean or well-smoothed images; check a 100 % face crop straight after | fixed (layer removed) |
| "Same vibe here as the other pic": I applied the open picture's look to the other one, he meant the reverse | Read "here" as the document on screen | When asked to move a look between two pictures, say which is source and which is target in the first reply before building; copying adjustment layers between documents works with `layer.duplicate(otherDoc)`, then a Curves to match the source's mean brightness | rule |
| DSCF6931-2 closed (and its temp file left TemporaryEdits) while my preview export was running; the half-made export duplicate `psmcp_tmpV` kept all layers, including Mihai's own opacity tweaks | He saved/closed it back to Lightroom mid-step (Edits.db changed at the same minute) | Same as the DSCF6828 case: check `app.documents` before every step; a leftover `psmcp_tmp*` duplicate is a full copy, never close it without asking | rule |
| Neon rave on clean flash portraits (DSCF7031, DSCF6919, 2026-12-08) | - | Gradient map in Color mode, ProPhoto `[13,9,28] 0, [62,30,152] 25, [117,50,175] 50, [187,77,117] 70, [205,125,181] 88, [245,233,241] 100` (= sRGB indigo, electric blue, purple, hot magenta, pink); keep the hero object out of the grade and give it a glow: Color Range with a Lab range (AM `ClrR` with `Mnm `/`Mxm ` `LbCl` objects, `Fzns`), stored as a channel and intersected with a box around the object, filled neon colour on two Screen layers (blur 20-35 and 100-160). Predefined "Yellows" found nothing in a ProPhoto doc, and fuzziness 40 caught skin (a yellow band on the face): use fuzziness ~8 and b* min ~30 | rule |
| A party edit came out at mean 36 vs 61 | In ProPhoto, Color Balance (shadows -6/0/+10) and a modest S-curve each darkened far more than they would in sRGB | Measure the mean with each layer off (`au.jsx` pattern) after building; in ProPhoto halve colour-balance values and lift the curve mid-point (128 -> 142) | fixed |
| Vibrance adjustment layer failed with "Illegal Argument" | Built with `mkAdj` and charID `Strt` | Type object class `vibrance` with keys `vibrance` and `saturation` (stringIDs) | fixed |
| Photoshop crashed and relaunched with "-Recovered" copies of the other documents; DSCF6920 (party edit, unsaved, opened from Lightroom) was not recovered and its layers were lost (2026-12-08) | Happened during `Dlt` on the user mask of a smart object that carried a Radial Blur smart filter, followed by a new selection; with 6 large 16-bit documents open | Don't delete masks on smart objects by script: fill the mask instead or make a fresh layer. With many big documents open, ask Mihai to save (PSD, his go-ahead) before risky steps; keep every recipe in the repo so a lost document can be rebuilt | rule |
| Party edit + strobe zoom, rebuilt after the crash (DSCF6920-2, 2026-12-08) | - | Group `Party edit - 08.12` over a copy of the original (Background hidden): Curves `0,0 30,20 128,150 205,230 255,255`; Color Balance shadows -2/0/+3, highlights +2/0/-1 (preserve luminosity); Vibrance +25; `Glow - soft flash` = stamp, Gaussian 60, Screen 22 %; grey Overlay grain (Add Noise 8 % mono, Blur 0.6, 70 %); vignette = inverted ellipse inset 6 %, feather 700, near-black, Multiply 45 %. Mean 60.5 -> 50 (sRGB). Then `FX - strobe zoom, blurred pulsing edges` (see next row) | rule |
| Radial Blur on a full-res 16-bit smart object crashed Photoshop (earlier the same day) | Radial Blur "Best" on 6240x4160 16-bit with 6 big documents open | Low-res route, still editable: stamp visible, shrink the stamp to 25 %, copy it into a small throwaway doc (same profile), convert to smart object there, Radial Blur zoom 50 Best as a smart filter (seconds at 1560 px), copy the smart object back, scale 400 %, align to 0,0, close the small doc. Mask with AM `Mk` mask `RvlS` from a feathered (450) inverted ellipse over the faces. The blur is double-click-editable inside the smart object; 100 % crops show no softness or steps from the upscale | fixed |
| "Popular rave look" (DSCF6904, 2026-12-08): web search says direct flash + grain + motion blur / drag shutter (indie-sleaze revival) dominates 2026 party feeds | - | Group `Rave flash - 08.12`: Curves `0,0 30,18 128,148 200,232 255,255`; Color Balance shadows -3/+1/+3 (teal), highlights +3/0/-2; Vibrance +30 / Sat +5; flash bloom Gaussian 50 Screen 25 %; grain 9 % at 80 %; vignette inset 5 % feather 700 Multiply 50 %. `FX - drag shutter, spinning light trails` = same low-res smart-object route as the strobe zoom, Radial Blur **Spin** 7 Best, blend **Lighten** 80 % (only the bright ghosts show, like a slow-shutter flash), mask hides feathered (300) ellipses on each face. Mean 62 -> 59 | rule |
| "Poster look" on DSCF6904 and DSCF6902 (2026-12-08) | - | Group `Rave poster - 08.12` above `Rave flash - 08.12`: stamp of the rave look as smart object, Median 3 + Surface Blur 10/20; Curves `0,0 20,32 64,92 140,172 255,255`; Posterize 8 at 14 % (faces masked out); Gradient Map with the row-113 ProPhoto stops (reads hot red and navy in sRGB); grey Overlay grain 9 %. Mean ~47. Whole chain (rave flash, drag shutter, poster) runs in 3 steps per photo with no crash, 8 documents open | rule |
| `Make` mask "not currently available" on a new adjustment layer | Adjustment layers already come with a white mask | Select the mask (`slct` Chnl `Msk `), fill the selection black, then select `RGB ` again. A failed `PSMCP.step` keeps the layers made before the error: list the stack and continue from there instead of re-running | fixed |
| Mihai wants an audit on request: how cool a photo is, and a better edit idea for its type from good precedents (2026-12-08) | - | `PHOTO-AUDIT.md` (steps, six-point score, photo types with precedent directions) + `photoshop/audit.jsx` (brightness, contrast, cast, colourfulness of the visible composite on a small sRGB copy). First run on DSCF6920-2 with the rave poster on: mean 42, contrast 120, colourfulness 50, cast a +30 (red) | rule |
| First audit: DSCF6920-2 (flash candid / dance floor), 2026-12-08 | Original 6.5/10 (moment 8, faces 6, composition 5, light 7, colour 5, sharp 8; colourfulness 14, contrast 164); rave poster 6/10 (colourfulness 50 but p98 only 134: one red, no highlights). A Curves "flash punch" on top of the gradient map made faces glare white and hair posterized, so it was removed: tone curves can't fix a saturated one-hue map because red highlights have low luminance | Push the input before the map (or give the map a bright top), never stretch the output after it. Recommended next: crop the distracting backs off the top, Nan Goldin-style warm flash (saturated skin, blue-green shadows, purple shirt toned down); waiting on Mihai | rule |
| Audit follow-up on DSCF6920-2: "Goldin warm flash" + crop (Mihai said yes, 2026-12-08) | ProPhoto again: Curves `0,0 40,30 128,134` took 6 off the mean, colour balance and vibrance ~1-2 each | Group `Goldin warm flash - 08.12` over his party edit (poster hidden): Hue/Sat -60/-8 masked by a Lab colour range for the purple shirt (L 5-85, a 20-100, b -90..-12, fuzziness 20) intersected with a box; Color Balance shadows -4/+2/+4, mids +3/0/-3, highs +2/0/-2; Vibrance +15 / Sat +8; Curves `0,0 30,24 128,142 255,255`. Crop 650,1000 - 5390,4160 (3:2) with AM `Crop` `Dlt ` false (Image > Reveal All undoes it). Audit after: mean 50, contrast 201, colourfulness 26. He had set the strobe zoom to 30 % and added his own "Light 1" layer: left as is | rule |
| Audit + edit DSCF6884-2: DJ duo posing with their gig poster, woman peeking under it (2026-12-08) | Original ~7/10 (moment 7, faces 8, composition 7, light 7, colour 6, sharp 8; mean 49, contrast 190, colourfulness 14, 19 % black). Type DJ/performer + flash: the printed poster is already the graphic hero, so no gradient map or posterize | Group `Press shot - 08.12` (club press photo + CineStill-style halation): Curves `0,0 30,20 128,148 210,236 255,255`; Color Balance shadows -3/0/+4, highs +2/0/-1; Vibrance +30; `Halation` = stamp, Levels 150-255, Gaussian 90, fill red [170,40,35] Multiply, Screen 45 %; grain 8 % at 65 %; vignette Multiply 35 %. After: mean 41, contrast 207, colourfulness 17, 37 % black (black clothes and booth: watch it if he says too dark) | rule |
| Audit + edit DSCF6973: couple kissing, her leg lifted, next to the "dj Comitet" booth (2026-12-08) | Original 6.5/10 (moment 9, faces 5 - hidden by the kiss, composition 7, light 6 flat, colour 4, sharp 7; mean 75, contrast 212, colourfulness 7.5 = almost grey already). Muted colour + graphic white lettering on black = black and white suits it better than any colour grade | Group `Club zine B&W - 08.12`: Black & White (R45 Y60 G40 C55 B15 M80); Curves `0,0 45,22 128,138 200,228 255,255`; faint warm Color Balance (mids +2/0/-2); flash bloom Gaussian 45 Screen 15 %; strong grain 10 % blur 0.7 at 80 %; vignette Multiply 45 %. After: mean 55, contrast 211, 20 % black | rule |
| Mihai's own pink/teal version of the rave poster (DSCF6902-Edit, 2026-12-08): "same vibe as this pic" | He changed my poster group himself: smoothed stamp at 0 % (smoothing off), added `Hue/Saturation 1` above the colour map (master hue -80, sat +27, light -1) in **Exclusion** at 86 %, group at 86 %. Red/navy turns to hot pink, magenta and mint-teal | Read his adjustment values with `executeActionGet` on the layer (`adjustment` list: hue/saturation/lightness) and rebuild exactly, don't eyeball. Applied to DSCF6973 as `Pink-teal poster - 08.12 (your DSCF6902 look)` over the B&W zine group: Curves lift, Posterize 8 at 14 %, row-113 map, his Hue/Sat in Exclusion 86 %, grain, group 86 %. Mean 63 | rule |
| "No, copy the way I did it" (DSCF6973, 2026-12-08) | I put only his Hue/Sat on top of my B&W version; he meant his whole stack. His look = the full `Rave flash` group (colour, drag shutter) under the poster group, with the smoothed stamp at 0 % | When he says "like this pic / the way I did it", dump the reference file's whole stack (`dump.jsx` pattern: `executeActionGet` per layer id, read `adjustment`, opacity, blend, masks) and rebuild every group in the same order, not just the layer that looks new. Skipped the 0 % smoothed stamp (invisible, expensive) and said so | fixed |
