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
| [`PHOTOSHOP-LESSONS.md`](PHOTOSHOP-LESSONS.md) | Standing rules, how to drive Photoshop (COM + JavaScript + Action Manager), the pixel pipeline, checks, methods that worked, and every mistake so far with the rule that prevents it. **Read this before any Photoshop session.** |
| [`LIGHTROOM-LESSONS.md`](LIGHTROOM-LESSONS.md) | Same for Lightroom Classic: rules, the plugin plan (`lightroom/`), install clicks, findings. **Read this before any Lightroom session.** |

There is no code to build yet: Claude drives Photoshop with PowerShell one-liners
(`New-Object -ComObject Photoshop.Application`, then `DoJavaScript`). If scripts or an MCP server for
Photoshop or Lightroom are added later, they go in this repo, not in MCP-Rev.

## Teach the repo

Add a row to section 5 of `PHOTOSHOP-LESSONS.md` (or section 6 of `LIGHTROOM-LESSONS.md`) in the same commit as any new finding.
