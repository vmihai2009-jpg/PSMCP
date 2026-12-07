# Photoshop helper kit

Three files that make each Photoshop step one short, tested call instead of a long one-off script.

| File | What it does |
|---|---|
| `PSMCP.psm1` | PowerShell commands: `Get-PsState`, `Get-PsLayers`, `Export-PsView`, `New-PsOption`, `Add-PsPatch`, `Read-PsImage`, `New-PsImage`, `Invoke-Psmcp`. |
| `psmcp.jsx` | The Photoshop-side script library each command loads: JSON results, one Undo per change, fast layer listing, cropped exports, option groups, patch placement. |
| `PsmcpPixels.cs` | Fast pixel reading and writing (`Psmcp.Img`): column and row means, mean/sd stats, crop, zoom, blit. Compiled once into `%LOCALAPPDATA%\PSMCP`. |

Usage examples are at the top of `PSMCP.psm1`. Rules for using it are in section 2 of `PHOTOSHOP-LESSONS.md`.

## First run on Mihai's machine (not done yet)

Written 2026-12-07 without access to Photoshop, so it has not run on Windows yet. In the first session that
uses it, before touching any real image:

1. Open a scratch copy of a layered PSD (or a new document with a few layers and a group). Never a real file.
2. `Get-PsState`: check every layer and group path, visibility and bounds against the Layers panel.
3. `Export-PsView` with and without `-Rect` and `-Scale 3`: open the PNGs and compare sizes and content.
4. `Read-PsImage` on that PNG and `ColumnMeans`: compare a few values with the old `GetPixel` method.
5. `New-PsOption` on two layers, one inside a group: check the group's place, the copies, hidden originals, one Undo.
6. `Add-PsPatch` with a PNG that has a transparent margin: check the patch lands exactly, and that `-Replace` swaps it.
7. Close the scratch document without saving. Record what failed and the fix as rows in section 5 of the lessons.
