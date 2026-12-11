# PSMCP: Photoshop and Lightroom with Claude

How Claude edits presentation images in Adobe Photoshop (facade options, entrance and reception views)
over COM from PowerShell, and in Adobe Lightroom Classic.

**Starting a Claude project for this repo? See [QUICKSTART.md](QUICKSTART.md).**

This repo was split out of [MCP-Rev](https://github.com/vmihai2009-jpg/MCP-Rev) on 2026-12-07 so the Photoshop
work is kept apart from the Revit add-ins. The git history of the Photoshop files came with it.

## What's here

| File | What it is |
|---|---|
| [`QUICKSTART.md`](QUICKSTART.md) | Project name, instructions and first message for a new Claude project. |
| [`QUICKSTART-CGI.md`](QUICKSTART-CGI.md) | Same for the CGI workflow: whitecard + mark-up to photoreal renders, run by Claude in ChatGPT. |
| [`photoshop/`](photoshop/) | Helper kit: `PSMCP.psm1` (PowerShell commands), `psmcp.jsx` (Photoshop script library), `PsmcpPixels.cs` (fast pixel reading). See section 2 of the lessons. |
| [`REFERENCE-MATCHING.md`](REFERENCE-MATCHING.md) | Giving an image the look of a reference: what Mihai provides, the analyser and layer builder (`reference/`), masks for local looks, limits. |
| [`skills/`](skills/) | Saved copies of the Claude skills: day-to-day presentation work, reference-style matching, `cgi-markup-prompts` (whitecard + mark-up to a ChatGPT/Gemini prompt pack) and `cgi-chatgpt-direct` (Claude runs those prompts in ChatGPT through Claude in Chrome; needs `cgi-markup-prompts`). To install one, copy its folder into `%USERPROFILE%\.claude\skills\`. |
| [`PHOTOSHOP-LESSONS.md`](PHOTOSHOP-LESSONS.md) | Standing rules, how to drive Photoshop (COM + JavaScript + Action Manager), the pixel pipeline, checks, methods that worked, and every mistake so far with the rule that prevents it. **Read this before any Photoshop session.** |
| [`LIGHTROOM-LESSONS.md`](LIGHTROOM-LESSONS.md) | Same for Lightroom Classic: rules, the plugin plan (`lightroom/`), install clicks, findings. **Read this before any Lightroom session.** |

Claude drives Photoshop over COM from PowerShell (`New-Object -ComObject Photoshop.Application`, then
`DoJavaScript`), through the helper kit in `photoshop/`. A proper MCP server built on that kit is the next
step once the kit has been tested on the real machine; Adobe's own local Photoshop MCP (private beta planned
for early 2027) is worth checking first. Scripts and servers for Photoshop or Lightroom go in this repo, not in MCP-Rev.

## Teach the repo

Add a row to section 5 of `PHOTOSHOP-LESSONS.md` (or section 6 of `LIGHTROOM-LESSONS.md`) in the same commit as any new finding.
