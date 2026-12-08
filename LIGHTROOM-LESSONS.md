# Lightroom Classic lessons

How Claude drives Adobe Lightroom Classic on Mihai's computer, and every finding so far with the rule
that goes with it. Started 2026-12-07. **Read this before any Lightroom work.** Add a row to section 6 in
the same commit as any new finding ("teach the repo"). Photoshop is in `PHOTOSHOP-LESSONS.md`.

## 1. Standing rules (Mihai's, Lightroom version)

1. **Every change goes in a new option:** a virtual copy (named after the option and the date) or a named
   develop snapshot. Never change the master photo's settings.
2. **One change, one named snapshot or preset,** named for what it does. Redo by replacing the snapshot,
   not by stacking new ones.
3. **Never export over a file, and never write to the real catalog** until Mihai says so. All testing is on
   a copy of a catalog.
4. **Don't touch Mihai's own edits, snapshots, presets or collections.** If one clashes, say so.
5. **Look before you report:** export a JPEG preview of the result and check zoomed crops before saying
   it is done.

## 2. How Claude drives Lightroom Classic

Lightroom Classic has no COM or scripting window. The only way in is a plugin written with Adobe's
Lightroom Classic SDK (Lua), which Lightroom loads itself. The plan:

- **Plugin:** `lightroom/PSMCP.lrdevplugin/` in this repo (a folder ending `.lrdevplugin` is what
  Lightroom recognises). Files: `Info.lua` (name, id `com.barrgazetas.psmcp`, menu items),
  `Bridge.lua` (the listener), `Commands.lua` (what each command does).
- **How Claude talks to it:** when Lightroom starts, the plugin opens a listener on the computer itself
  only (localhost, using the SDK's `LrSocket`, two ports: one for commands, one for answers). Nothing is
  reachable from outside the computer. Claude sends one line of JSON per command from PowerShell
  (Windows) or the terminal (Mac) and reads the answer, the same way it drives Photoshop over COM.
- **Commands, first version (read-only first, then safe writes):**

  | Command | What it does | Writes to catalog? |
  |---|---|---|
  | `ping` | Lightroom and plugin versions, catalog path | no |
  | `listSelected` / `find` | Photos selected or matching a name: file, size, rating, virtual copy or master | no |
  | `getDevelop` | Read a photo's current develop settings and snapshot names | no |
  | `exportPreview` | Export a JPEG of a photo to a temp folder for Claude to look at (never next to the original) | no |
  | `makeVirtualCopy` | Make a named virtual copy (the "new option") | yes |
  | `applyDevelop` | Apply named settings to a virtual copy (exposure, white balance, highlights, etc.) | yes |
  | `snapshot` | Save a named develop snapshot on the virtual copy | yes |

  Writes go through `catalog:withWriteAccessDo` with a readable history name, so each one shows in
  Lightroom's History panel and can be undone with Ctrl/Cmd+Z.
- **Safety switch:** the plugin refuses every "yes" command unless the open catalog's file name contains
  `TEST` (e.g. `Photos TEST.lrcat`). Mihai lifts this in the plugin's settings only when he says so.
- **Until the plugin works:** do Lightroom-style edits with Camera Raw inside Photoshop, as a smart filter
  (same engine, same sliders).

## 3. Installing the plugin (what Mihai clicks)

One-off, about two minutes:
1. Make the test catalog: close Lightroom, find the catalog folder (Lightroom shows it under
   **Edit > Catalog Settings > General > Location** on Windows, **Lightroom Classic > Catalog Settings** on
   Mac), copy the whole folder, and rename the `.lrcat` file in the copy so it contains `TEST`.
   (Claude can do this copy itself once the computer is linked.)
2. Open the copy: **File > Open Catalog...** and pick the `TEST` file.
3. **File > Plug-in Manager...** > **Add** (bottom left) > choose the folder
   `PSMCP\lightroom\PSMCP.lrdevplugin` > **Select Folder** / **Add Plug-in**.
4. Check it shows a green light and "Installed and running", then **Done**.
5. If Windows Firewall asks about Lightroom, choose **Cancel** / do not allow: the plugin only needs the
   computer itself, not the network.

To switch it off: **File > Plug-in Manager** > select PSMCP > **Disable** (or **Remove**).

## 4. Checking a result

- Export a preview (`exportPreview`) and look at 1x and 2-4x crops of the changed areas.
- Compare `getDevelop` before and after: only the intended settings should change.
- Confirm the master photo's settings are unchanged.

## 5. Methods that worked

| Job | Method |
|---|---|
| Give a whole folder one photo's look (cloud Lightroom, Comitet 08.12) | On the source photo: **Photo > Choose Edit Settings to Copy...**, untick Exposure (each photo keeps its own), Crop, Masking and Remove, then **Copy**. Grid (`g`), **Edit > Select All**, Cmd-click each photo to leave out (wait ~1.5 s between clicks, or two quick clicks count as a double-click and open the photo), check the "N of M photos" count, then **Photo > Paste to Entire Selection** and OK. Verify from the `.xmp` files: settings changed only where intended, skipped files byte-identical to the backup. 191 photos took about 20 s. |
| Match a reference image's look | `reference/match_reference.py` also writes `preset.xmp` (per-channel point curves, HSL, vignette, grain). Import it as a preset and apply it to a named virtual copy. Not yet tried in Lightroom (2026-12-07). |

## 6. Findings and rules

| Seen | Cause | Rule | State |
|---|---|---|---|
| Lightroom Classic can't be scripted from outside | No COM / AppleScript dictionary | Drive it through our own SDK plugin talking over localhost | plan |
| First check (2026-12-07) couldn't reach the computer | Claude app on the Photoshop computer not open/linked to the project | Before Photoshop/Lightroom work, check the computer is linked; ask Mihai to open the Claude desktop app there | rule |
| Reference-match preset can't use blend modes | Lightroom has none; HSL has 8 ranges vs Photoshop's 6 and different slider strengths | The preset's curves are direct per-channel matches; treat it as a starting point and check the virtual copy | rule |
| Mihai's MacBook runs **Adobe Lightroom** (cloud, bundle id `com.adobe.lightroomCC`), not Lightroom Classic (2026-12-08) | Found with the app list while starting the Classic Chrome job | The Lua plugin route only works in Classic. On this Mac drive Lightroom through its window (computer use): read the selected photo's look, save it as a preset, apply it to **versions** (Lightroom's virtual copies). Check which app is running before planning | rule |
| Mihai: "don't mess with the more creative ones for now" (2026-12-08) | Some photos already carry creative edits | Before a batch look, list which photos are plain and which are already creative; apply only to the plain ones and show Mihai the split first | rule |
| Cloud Lightroom on the Mac edits local photos (Desktop/Comitet, Fujifilm RAF) and writes each photo's settings to an `.xmp` sidecar next to it (2026-12-08) | Local-folder photos, not synced ones; the cloud catalog `Managed Catalog.mcat` held only 18 docs | Read the look of any photo from its `.xmp` (plain text, `crs:` settings) instead of from the screen; the newest `.xmp` is the photo just edited. Back the `.xmp` files up to `~/Documents/Claude Stuff/Lightroom backups/` before any batch change. Never write the `.xmp` files directly | rule |
| Lightroom's main window wasn't capturable: it sat on another macOS desktop (Space), and the window list showed only ~30 hidden dialogs | Off-Space window | Ask Mihai to switch to Lightroom's desktop (or drag the window to the main one) before driving it; menus still work from anywhere | rule |
| Comitet set (08.12): all photos already Classic Chrome v2 with one shared base grade; creative ones are recognisable from their settings (grain > 0, WB 2750, colour-grade midtone sat 31) | | Sort plain vs creative by reading the `.xmp` values, then show Mihai the split | rule |
| Create Version (local photos) seemed to do nothing: the Versions panel kept showing only "Original" (2026-12-08) | The panel doesn't refresh; the versions were saved into the photo's `.xmp` as `crss:SavedSettings` snapshots. Four attempts left four copies | Create a version once, then check the `.xmp` for `crss:Name="..."` instead of retrying. Delete extra copies from the Versions panel | rule |
| Clicks on Lightroom's right-hand panel went to "Phone", grid clicks refused | The Phone app's window (iPhone calls) sat invisibly over that part of the screen | Hide it (`System Events` set visible of process "Phone" to false) while working, show it again afterwards | fixed |
| Background (app_*) control can't type in Lightroom dialogs or use clipboard menu items (Copy Edit Settings) while Mihai has Lightroom in front | Background input limits | Ask for full-screen control for UI-heavy Lightroom steps; read results from the `.xmp` files and screenshots | rule |
| Double-clicking a slider's value resets it to 0 (it doesn't open the number for typing) | Lightroom behaviour | Use it deliberately only when 0 is the target; otherwise drag or use the keyboard | rule |
| Grid labels: in Lightroom's grid the file name sits **above** its thumbnail | Easy to misread by one row | Confirm by a pair you know (e.g. `-2` duplicate next to its original) before Cmd-clicking | rule |
| Writing settings straight into a photo's `.xmp` while cloud Lightroom is open does nothing: it keeps its own copy (slider stayed at 0 after the file said +1.05, even after moving away and back) (2026-12-08) | Lightroom caches local-photo edits internally and only writes the `.xmp` out | Never write `.xmp` files to change looks; restore any test file at once. Screen-free routes: Lightroom Classic + plugin, or background app_* control | rule |
| "Too dark" after a batch paste: photos never edited before stayed at exposure 0 (camera underexposed the flash shots ~1-2 stops) | Paste skipped exposure on purpose | Measure brightness from each RAF's built-in JPEG (offset at byte 84 of the RAF, shrink with `sips`, mean linear luminance); fitted to Mihai's own choices, exposure ≈ -2.55 - log2(mean) (spread ±1). Fix with Auto Settings, then re-paste the look without exposure. Mean < 0.003 = flash misfire, skip | rule |
