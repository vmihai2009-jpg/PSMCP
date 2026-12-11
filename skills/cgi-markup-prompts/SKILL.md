---
name: cgi-markup-prompts
description: Turn whitecard CGI renders plus a client/architect mark-up (PDF or images with labelled material callouts and photo insets) into a ready-to-use ChatGPT / Gemini image-edit pack: whitecards, mark-up pages, and a PROMPTS.md with global "don't change geometry" rules, one numbered prompt per view, A/B variants for "test both" notes, and follow-up fix prompts, zipped. Use when the user wants AI image prompts for material replacements, CGI mark-ups, whitecard to photoreal, or "make a prompt for ChatGPT/Gemini/Nano Banana" from renders.
---

# CGI mark-up → ChatGPT/Gemini prompt pack

This worked well first time on 20 Moorgate (Dec 2026): two whitecards plus a 2-page mark-up PDF → a zip the user dropped into ChatGPT. Repeat that method.

## 1. Gather inputs
- **Whitecards:** usually attached to the chat as images. Their temp paths are shown in the message (`...\images\1.webp` etc.). Copy them out, because temp folders get cleared.
- **Mark-up:** usually a PDF (often large, >10 MB). Render every page to PNG at about 2000 px wide, then look at each page.
  - **Windows PC (Claude Code):** Python and poppler aren't installed there, so use the bundled script:
    `powershell -ExecutionPolicy Bypass -File "<this skill's folder>\render-pdf.ps1" -Pdf "<pdf>" -Out "<scratch>\cgi"`
  - **Linux sandbox (claude.ai / Cowork):** `pdftoppm -png -scale-to 2000 in.pdf out/p`, or Python PyMuPDF (`page.get_pixmap(dpi=150)`).
- If the mark-up is already images, use them as they are.

## 2. Read every callout
For each mark-up page:
- **Match it to a whitecard** by camera and geometry. The page order often differs from the attachment order.
- **List every red label / bubble and what it points at.** Include the small ones: "Terrazzo B" tags, "shadow gap", hand-typed signage text ("20 MOORGATE"), placeholder lists ("Tenants directory"), "People and decor/artwork", "Feature lighting".
- **Describe each circular photo inset in words.** For example: red terrazzo with white/cream/grey chips; warm oak vertical panels with shadow joints; timber coffer with concealed LED. The image model uses the inset only loosely, so the words carry it.
- **Note cross-references** like "same tone as Terrazzo B" and carry the material through to every element that uses it.
- **Note "test both" / "or" / "test X too"** and turn each into VARIANT A / VARIANT B.
- **Fill in anything unlabelled** (walls, other ceilings) with a sensible neutral, such as warm white matt plaster, so the model doesn't invent anything.

## 3. Build the pack
Folder `<Project>-CGI-pack/` plus a zip of it. On the PC this goes in `Documents\Claude\`; in a sandbox it goes in the outputs folder.
- `ViewN_<Name>_whitecard.<ext>`: the BASE image to edit
- `ViewN_<Name>_markup.png`: reference only
- `PROMPTS.md`: use the template below

Zip it (`Compress-Archive` on Windows, `zip -r` on Linux) and hand the zip to the user as a downloadable file.

## 4. PROMPTS.md template

````
# <Project> – <space> CGI material pass

## Files
(table: file → BASE to edit / reference only)

## INSTRUCTIONS FOR CHATGPT: render queue
Unzip this pack, then work through EVERY render below without stopping to ask. Each one is a separate image edit of that view's whitecard, using GLOBAL RULES plus that view's prompt and the files on its "Attach" line. Generate 2 takes of each item. The user picks and stitches the best parts. Keep going until the queue is done, then say which renders followed the brief best.

(table: # | View | Variant: one row per view × variant)

## Notes for the user
- Drop the zip in and say: "Follow PROMPTS.md and run the whole render queue."
- If geometry drifts, do two passes: materials first, then people/decor.
- Gemini (Nano Banana) usually holds geometry better than ChatGPT.

## GLOBAL RULES
```
You are editing an architectural interior CGI. Image 1 is the BASE whitecard render, so edit THIS image. Image 2 is a client mark-up of the same view. The red labels and the circular photo insets show the materials wanted in each area. Use Image 2 ONLY as a material/colour reference. Do NOT copy the labels, circles or text into the output.

STRICT CONSTRAINTS:
- Keep the exact camera, lens, perspective, framing and aspect ratio of Image 1.
- Keep all geometry identical: <list the key elements of this scene: stair, balustrade bar spacing, coffer grid, windows, planters, gates...>. Do not add, remove, move or resize architecture.
- Keep the existing sunlight direction, sun patches/shadows and the sky in the windows.
- This is a material replacement and dressing pass only. Apply realistic PBR materials with correct reflections, roughness and scale.
- Output: photoreal, high-end <building type>, soft natural daylight, neutral white balance, crisp architectural photography (24mm tilt-shift look), no warped lines, full resolution.
```

## VIEW N – <name>
```
Apply these changes to Image 1:
1. <ELEMENT IN CAPS, located by position in the frame>: <material, colour, finish, grain/chip/vein description, joints, lighting>. [VARIANT A: ...] [VARIANT B: ...]
...
n. PEOPLE & DECOR: <how many, what they're doing, art/objects>. Calm, premium, uncluttered.
n+1. Walls not otherwise noted: warm white matt plaster.
```

## Follow-up tweak prompts
- Less saturated / adjust tone of <key material>
- "Geometry has drifted. Redo it, matching <bars/mullions> in Image 1 exactly."
- "Remove any labels or text that came through from the mark-up."
- "Same image, swap <element> to variant B."
````

## Revision rounds (learned on round 2)
- **Label colours:** mark-ups may colour-code labels, e.g. green = approved/keep and red = change. Say so in PROMPTS.md and in the global rules. Still describe the green items briefly so they stay put.
- **Swatches:** crop each material swatch or inspo photo out of the mark-up pages into its own `ref_*.png` (System.Drawing `Bitmap.Clone` on the rendered page). Number them in the prompt ("Image 3 = Terrazzo A"). The model matches a clean swatch far better than a small circle on a busy mark-up.
- **Notes about what the AI got wrong last time** ("Gemini added a 3rd lift", "made some bits bronze") become explicit negatives in the view prompt and in the follow-ups.
- **Dashed lines** on the floor usually mark a material split. Tie the split to an inlay line in the whitecard if there is one.
- **Exact text:** copy signage and directory text out line by line, and fix obvious typos ("Soace" → "Space").
- **Missing references:** when a reference is named but not supplied ("see Pieter's mood board"), flag it and give the user a line to add if they attach it.
- **Later rounds** often mark up the previous AI RENDER instead of a whitecard. Then the base is that render, and the global rules switch to "targeted revisions: change ONLY the listed items, keep everything else". List the approved items as "keep exactly". Check the existing text in the render against the brief: in round 3 the directory had silently dropped a line ("5 Tenant Space").
- **Blank pages** in the PDF: skip them.
- **Named products** (e.g. Audo Hashira Linear): give the name plus a plain description of the form.

## Writing rules that made it work
- **Name each element** by its position in the frame ("the block at the right end of the planter", "band between the upper and lower windows on the right") so the model finds it without the mark-up.
- **One numbered item per element**, ceilings first and floor/people last.
- **Spell out shared materials every time** rather than saying "as above". Each item should stand on its own.
- **Keep any signage text the user typed exactly**, in quotes.
- **Uploading:** by default the user uploads. Upload to ChatGPT yourself ONLY when the user says so in chat for this job (Mihai OK'd it once, Dec 2026; ask again each new job). Never send anything to any other service.

## Running the queue in ChatGPT yourself (Claude in Chrome), learned Dec 2026
- `list_connected_browsers` first; if empty, the extension isn't reaching the session. Ask the user to reopen Chrome / sign in to the extension, then retry.
- Upload: `find` "input type=file for attaching photos" → `file_upload` with the files in prompt order (draft, mask, precedent). New chat per view.
- Type the prompt as ONE paragraph (Enter sends). Long `type` actions can report a timeout but still finish: check the contenteditable's `innerText.length` before sending.
- Focus the box with JS `document.querySelector('[contenteditable="true"]').focus()`: coordinate clicks miss after the page scrolls.
- **Wait idle, not with screenshots** (user asked): a JS poll loop counting `img[alt^="Imagine generat"]` (Romanian UI; naturalWidth>500), max ~38 s per call (Runtime.evaluate times out at 45 s; whole batches also time out, so keep a batch to 1–2 polls). An image takes ~40–90 s.
- Save: JS anchor with `download` on the newest generated img's blob src → Downloads → move into `<pack>\outputs\`. The DOM virtualises old images, so take index -1 and check MD5s differ. Chrome blocks automatic downloads after ~7 files: ask the user to allow downloads for chatgpt.com, or to save the last ones.
- Return sometimes doesn't send: if the poll sees no reply, check the box still holds the text and click the send button.
- Move downloads by EXACT file name only, never a wildcard: an `R*.png` move once swept 41 of the user's own files out of Downloads.
- System.Drawing can't read .webp; for swatches in a webp, attach the whole page instead of cropping.
- Before inventing lighting, look in the project's specialist lighting folder (e.g. 18 Degrees reports) and reuse their proposal for that space.
- Attaching an earlier RENDER as a "materials only" reference pulls its geometry in (R13 lobby, Dec 2026: the ceiling went 2% LOWER). To fix geometry, attach draft + material ID + palette and describe the materials in words. Then nudge with a follow-up in the same chat quoting measured vs target % ("ceiling line at 38.2%, must be 36.6%"); that got within ~1%.
- Measure, don't eyeball: scan a pixel column (System.Drawing GetPixel, brightness jumps) on a stretch of back wall clear of the lights to get the ceiling and floor lines as % of height.
- Read each output and check key edges against the draft (scale x 0.836 for 2000→1672 px). Results held geometry well with the material ID mask.

## Close
The user WANTS many outputs: they stitch the best parts of several renders together. Always include the render queue (every view × variant, 2 takes each) so ChatGPT keeps rendering without stopping; never write "one view per chat". Tell the user what's in the zip. Dropping the pack zip straight into ChatGPT works (confirmed on round 1), with "Follow PROMPTS.md: do View 1". Remind the user not to confuse it with this skill's own zip, which has no images. Mention any interpretations you made (e.g. what "Terrazzo B" was taken to be) and which items have A/B variants.
