---
name: architecture-presentation-images
description: Edit Barr Gazetas presentation images (facade options, entrance and reception views, site photos) in Photoshop or Lightroom Classic on Mihai's computer, following the PSMCP repo lessons.
---

# Architecture presentation images (PSMCP)

Day-to-day edits to Mihai's presentation images: facade options (brick, frames, glazing, reveals),
entrance and reception views, photo clean-ups and tone/colour fixes, in Adobe Photoshop or Lightroom
Classic on his computer. Mihai is an architect, not a coder: plain language, lead with the result,
never ask him to run code.

## 1. Before anything else

1. **Read the repo.** `vmihai2009-jpg/PSMCP` (clone it if it isn't in the workspace):
   `PHOTOSHOP-LESSONS.md` before any Photoshop work, `LIGHTROOM-LESSONS.md` before any Lightroom work,
   `photoshop/README.md` for the helper kit, `REFERENCE-MATCHING.md` if a reference look is involved.
   The lessons win over this skill where they differ: they are newer.
2. **Check the computer is reachable** (device tools linked to the thread). If not, say so in one line
   and do only what doesn't need it (planning, scripts, lessons).
3. **Tell Mihai what you need from him, in one short list, only the items still missing** (section 2).
   Then start on everything that doesn't depend on them.

## 2. What to ask Mihai for (only what's missing)

| Job | Needed from Mihai |
|---|---|
| Any Photoshop job | Claude desktop app open on the Photoshop computer; Photoshop open with **the file open** (or its path); which **option name** to use for the new group. |
| Facade option (brick, frames, transoms, reveals, recess) | Which bays / windows; the rule in words ("brick runs to the frame on the outer bays", "frames like bay 2"); a sketch or marked-up screenshot if the change is spatial; dimensions only if they matter (otherwise everything is measured from the image). |
| Entrance / reception view | What changes (material, light, signage, people, furniture) and any reference image or product photo. |
| Photo clean-up | What to remove or keep (cars, scaffolding, people, signage). |
| Tone / colour / "make it look like this" | The reference image, and what to take from it (colour only? mood? grain?). See the reference-style-match skill. |
| Lightroom | The photo's name or folder; for now, edits happen on a **TEST copy of the catalog** only (plugin safety switch). |
| Saving | An explicit **"save it"** (and the file name if it's a JPEG/PNG: it gets saved as a new .psd). |

Don't ask for what can be measured (sizes, positions, colours) or what the lessons already answer.

## 3. Standing rules (never break)

1. **Every change goes in a new option:** Photoshop = a new layer group named after the option and the
   date (e.g. `Brick - call 02.12 (no transoms)`), copies of the changed layers inside, originals hidden
   (`New-PsOption` does this). Lightroom = a named virtual copy or snapshot. Never edit originals.
2. **One change, one named layer** (or snapshot/preset), named for what it does. Redo by replacing.
3. **Never save, export over or overwrite** without Mihai's go-ahead. JPEG/PNG sources become a new .psd.
4. **Don't touch Mihai's own layers, edits or presets.** If one clashes, hide it (never delete) and tell him.
5. **Look before you report:** export, check 1x and 2-4x zoomed crops of every changed area, check seams,
   compare with an untouched bay.
6. **Measure, never guess** sizes, positions and colours: column/row means over a band of rows.

## 4. How to work

- Photoshop over COM from PowerShell with the helper kit: `Import-Module <repo>\photoshop\PSMCP.psm1 -Force`;
  `Get-PsState` first (whole layer stack), `New-PsOption`, `Export-PsView -Rect ... -Scale 3`,
  `Read-PsImage`, `Add-PsPatch`, `Invoke-Psmcp`. One round trip per step, one Undo per named change.
- Precise work (frames, brick, reveals): the pixel pipeline in the lessons (export, measure, build the
  patch as a PNG, place it by its actual bounds, export and look). Reuse the "Methods that worked" table
  before inventing a new method.
- Lightroom: through the PSMCP Lightroom plugin (TEST catalog only) once it exists; until then do the same
  edit with Camera Raw as a smart filter in Photoshop.
- Keep a progress checklist; report results with a before/after crop image, not a description.

## 5. After every session: teach the repo

Add each new finding as a row in the lessons table (Seen | Cause | Rule | State) and any new working method
to "Methods that worked", in the same commit as the work; commit, push and merge in PSMCP (allowed at will).
Revit work belongs to the separate MCP-Rev project: keep the two apart.
