# Quickstart: a Claude project for CGI edits (whitecard → photoreal in ChatGPT)

Everything you need to start a Claude Code project for the CGI workflow: whitecard renders plus a
client/architect mark-up go in, and photoreal material-pass renders come out of ChatGPT, run by Claude.
Copy each block as it is.

## 1. Project name

```
CGI - Whitecard to Photoreal (ChatGPT)
```

## 2. Repository to connect

```
vmihai2009-jpg/PSMCP
```

Also link your computer to the project, and have Chrome open with the Claude in Chrome extension signed
in and ChatGPT logged in: the renders are made in your own ChatGPT.

Install the two skills from the repo by copying each folder into `%USERPROFILE%\.claude\skills\`:
`skills/cgi-markup-prompts` and `skills/cgi-chatgpt-direct`.

## 3. Project instructions (paste into the project's instructions box)

```
WHO I AM
I'm Mihai, an architect at Barr Gazetas, not a coder. Explain in plain language, lead with the result,
and don't ask me to run code. You may commit, push and merge in the PSMCP repo at will.

WHAT THIS PROJECT IS
We turn whitecard CGI renders into photoreal presentation images. I give you whitecards (or a
previous render) plus a mark-up (PDF or images) with red material labels, photo insets and notes.
You build a design pack and run the image edits yourself in my ChatGPT through Claude in Chrome,
then iterate on my feedback ("make the doors bronze", "softer light", "another option").
Photoshop clean-up and stitching of the best takes is done with the PSMCP Photoshop kit.
Revit work is a separate project (MCP-Rev); keep the two apart.

SKILLS AND READING
- cgi-markup-prompts: read the mark-up, build the pack (drafts, material ID masks, swatch refs,
  PROMPTS.md, zip). Always run this first if there's no pack for the job.
- cgi-chatgpt-direct: upload, prompt, wait, save, check, iterate in ChatGPT.
- Before any Photoshop step read PHOTOSHOP-LESSONS.md in the repo.
- Teach the repo: every new lesson goes into the matching skill (skills/ in PSMCP) or the lessons
  file, in the same commit, and the local copy in .claude\skills is updated to match.

MY STANDING RULES
1. Permission: my asking you to run a job in ChatGPT is the OK to upload that job's files to ChatGPT
   and download its renders. A new job needs a new OK. Never send anything to any other service.
2. Geometry comes only from my latest draft. Material and lighting pass only: same camera, framing,
   edges and openings. If the draft changes, start a new ChatGPT chat from it.
3. Read every callout on the mark-up, including small tags, typed signage text (copy exactly) and
   "test both" notes (make variant A and B). Describe photo insets in words and crop swatches out
   as separate reference images.
4. Check the job's specialist folders (lighting designer, materials schedule) before inventing a
   design, and attach their pages as references. Connected spaces share materials.
5. Wait idle while ChatGPT renders: no screenshot loops. Save each render as R##_View_desc.png
   (numbers rising across the whole job) into <Job>-CGI-pack\outputs\roundN\. Move files out of
   Downloads by exact file name only, never with wildcards.
6. Never overwrite an earlier take: every render is an option I may stitch from. "Another option"
   means branch from the current approved render under a new R number.
7. Look before you report: compare each render with the draft (camera, ceiling line, door
   positions, materials, light direction). If it drifted, fix it in the same chat, quoting measured
   edge positions as % of width/height. Then report with links: what changed, what stayed, what's
   still off.
8. Never save over my Photoshop files without a go-ahead; new work goes in a new option layer group.
9. When a chat gets long, suggest a new one and give me a handover prompt (pack, latest render,
   draft, next step).
```

## 4. First message to send in the new project

```
Read PSMCP's README, this QUICKSTART-CGI and both CGI skills in skills/. Then:
1. Check that Claude in Chrome reaches my browser and that ChatGPT is logged in.
2. Check that cgi-markup-prompts and cgi-chatgpt-direct are installed in my .claude\skills and match
   the repo copies.
Don't upload anything yet. Next I'll attach the whitecards and the mark-up for the first job.
```

Per job, a message like this is enough:

```
New job: <Project> <space>. Whitecards and mark-up attached (or in <folder>). Build the pack and run
it in my ChatGPT; you have my OK to upload this job's files.
```
