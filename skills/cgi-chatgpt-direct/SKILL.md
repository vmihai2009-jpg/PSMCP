---
name: cgi-chatgpt-direct
description: Run CGI image edits straight in the user's ChatGPT through Claude in Chrome. Build the design pack (drafts, material ID masks, references, prompts, zip) with cgi-markup-prompts, upload the images, write and send each prompt, wait idle, save and crop the renders, check them against the draft, and iterate on feedback ("make the doors bronze", "softer god rays", "another option"). Use when the user wants you to do the ChatGPT/Gemini render work yourself instead of handing over prompts, or says "you drive ChatGPT", "run it in ChatGPT", "do the CGI edits for me".
---

# CGI edits run directly in ChatGPT

This skill drives ChatGPT through Claude in Chrome. Build the pack and write the prompts with **cgi-markup-prompts**: invoke it first if there's no pack yet. This skill only covers running the prompts and iterating.

## 0. Setup (once per job)
- **Permission:** the user's request to run this job in ChatGPT is the approval to upload the job's files to ChatGPT and download its renders. A new job needs a new yes.
- **Chrome tools:** load them all with one ToolSearch call: tabs_context_mcp, navigate, computer, find, file_upload, javascript_tool, browser_batch.
- **Pack folder:** `Documents\Claude\<Job>-CGI-pack\`, with outputs in `outputs\` and `outputs\roundN\`. The zip lives next to the folder; refresh it when the pack changes.
- **ChatGPT interface:** it should be in English. Generated images have alt text "Generated image".
- **Downloads:** Chrome must allow automatic downloads from chatgpt.com. If a download is blocked, ask the user to allow it.

## 1. Send a job (one browser_batch)
1. To start a new chat, `navigate` to https://chatgpt.com/. Then `find` "Attach photos file input (type=file)".
2. `file_upload` the images in a fixed order:
   1. the DRAFT to edit;
   2. its MATERIAL-ID mask;
   3. references, such as lighting, the palette, the connected view already rendered, or a door photo.
   Paths must be inside the pack. Attach whole pages instead of cropping them.
3. Focus the input with JS (`document.querySelector('[contenteditable="true"]').focus()`), then type the prompt as one paragraph.
4. `find` "Send prompt button" and click it. Never rely on Return to send: it sometimes leaves the message unsent.

### Prompt skeleton
Start the prompt with "Generate an edited image." Then cover these points in order:
- **Base:** "IMAGE 1 is the BASE draft: edit THIS image."
- **Mask:** "IMAGE 2 is its pixel-aligned material ID mask (locate surfaces only, never output its colours)."
- **Geometry:** "Keep exactly Image 1's camera, perspective, scale, framing, aspect ratio; every edge stays at the same pixel position. Material and lighting pass only."
- **References:** what each of Images 3 to N is for.
- **Changes:** numbered CHANGES, one per surface, naming its mask colour and the palette material name.
- **Close:** "No people / no text" as needed.

For follow-ups in the same chat, use "Edit the image you just made. Keep EVERYTHING else exactly the same." and then list only the change.

## 2. Wait idle, then save
Don't take screenshots or poll repeatedly while ChatGPT works. Each JS wait must be at most 38 s, because the call times out at 45 s. Wait 15 s first, then loop while the end of the page still shows progress:

```js
const tail=()=>document.body.innerText.slice(-300);
let n=0; while(/\d+%|Creating image|final touches|Thinking/.test(tail())&&n<38){await new Promise(r=>setTimeout(r,1000));n++}
const im=[...document.querySelectorAll('img')].filter(i=>/generat/i.test(i.alt)&&i.naturalWidth>500);
const a=document.createElement('a');a.href=im[im.length-1].src;a.download='R##_View_desc.png';document.body.appendChild(a);a.click();a.remove();
```

- Use `R##` numbering, increasing across the whole job, and say what changed in the file name, for example `R17_Ramp_final.png`.
- Don't save on image count alone: while the new image is at "89%", the last image on the page is still the previous one.
- After downloading, check the file's hash differs from the previous render. If it matches, delete it and wait again.
- Move the file from Downloads by **exact file name only**. Never use wildcards: they swept up the user's own files once.
- If the user asked for a crop (for example, hiding a waste store), save `_CROP.png` next to the render, using the same rectangle every time.

## 3. Check before reporting
Read the image and compare it with the draft:
- the camera and the ceiling line;
- door and opening positions;
- materials against the palette;
- for light, the direction and projection: a window's light falls on the opposite wall, foreshortened in that wall's plane, lower than the window.

If it drifted, send a fix in the same chat. When geometry drifts, give the draft's measured edge positions as percentages of width and height.

Report with links to the files: what changed, what stayed, and anything still off. Keep earlier takes as options, and never overwrite them.

## 4. Lessons learnt
- The user's latest draft is the only source of geometry. If it changes (for example, a repaired draft), start a new chat from it.
- Check the job's specialist folders (lighting designer, materials schedule) before inventing designs, and attach their pages as references.
- Connected spaces (a ramp and a lobby) must share materials. Attach the approved render of the other space.
- Lights must match the ceiling build-up in the whitecard: recessed into a ceiling, not hung from a soffit.
- ChatGPT draws unequal door leaves badly. Fix the geometry in the draft instead of prompting for it.
- "Another option" means branch from the current approved render and save under a new R number.
- If the user complains a render is too dark, lighten the specific material, not the whole image.
- Suggest a new chat when this conversation gets long, and give a handover prompt naming the pack, the latest render, the draft and the next step.
