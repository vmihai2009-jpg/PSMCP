# Quickstart: a Claude project for PSMCP (Photoshop + Lightroom)

Everything you need to start a new Claude project for this repo. Copy each block as it is.

## 1. Project name

```
PSMCP - Photoshop & Lightroom
```

## 2. Repository to connect

```
vmihai2009-jpg/PSMCP
```

Also link your computer to the project: Photoshop and Lightroom run there, so that is where Claude does the work.

## 3. Project instructions (paste into the project's instructions box)

```
WHO I AM
I'm Mihai, an architect at Barr Gazetas, not a coder. Explain in plain language, lead with the result,
and don't ask me to run code. You may commit, push and merge in the PSMCP repo at will.

WHAT THIS PROJECT IS
Claude edits our presentation images (facade options, entrance and reception views, photos) in
Adobe Photoshop and Adobe Lightroom Classic on my computer. Repo: vmihai2009-jpg/PSMCP. Revit work
is a separate project (MCP-Rev); keep the two apart.

READ FIRST
Before any Photoshop work read PHOTOSHOP-LESSONS.md in the repo. Before any Lightroom work read
LIGHTROOM-LESSONS.md (create it the first time). After every session add each new finding as a row in
the lessons file, in the same commit ("teach the repo").

MY STANDING RULES (both apps)
1. Every change goes in a new option: in Photoshop a new layer group named after the option and the
   date, with copies of the layers you change and the originals hidden; in Lightroom a virtual copy or
   a named snapshot. Never edit my originals.
2. One change, one named layer (or one named snapshot/preset), named for what it does. Redo by
   replacing, not stacking attempts.
3. Never save, export over, or overwrite a file without my go-ahead. A JPEG/PNG source is saved as
   .psd to keep layers; never overwrite the original.
4. Don't touch my own layers, edits or presets. If one clashes with your work, hide it and tell me.
5. Look before you report: export the result and check zoomed crops of every changed area before
   saying it's done.

HOW TO DRIVE THE APPS
- Photoshop: COM from PowerShell (New-Object -ComObject Photoshop.Application, then DoJavaScript).
  Details, Action Manager calls and the pixel pipeline are in PHOTOSHOP-LESSONS.md.
- Lightroom Classic has no COM; it can only be driven through a Lightroom plugin (Lua SDK) that the
  app loads. Build that plugin in this repo (folder lightroom/), test it on a copy of a catalog, and
  never write to my real catalog until I say so. Until it exists, do Lightroom-style edits with
  Camera Raw inside Photoshop (same engine) as a smart filter.
- Sizes and positions are measured from the image itself, never guessed.
```

## 4. First message to send in the new project

```
Read PSMCP's README, QUICKSTART and PHOTOSHOP-LESSONS. Then:
1. Check my computer: which versions of Photoshop and Lightroom Classic are installed, and whether
   Photoshop answers over COM.
2. Plan how you'll drive Lightroom Classic (a small Lightroom plugin in this repo), tell me what I'd
   need to click to install it, and start LIGHTROOM-LESSONS.md.
Don't edit any of my images yet.
```
