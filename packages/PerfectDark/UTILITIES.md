# Perfect Dark Utilities

The utilities are available from the **HOS Perfect Dark Utilities** shelf.

## Perfect Dark Setup

1. Open **HOS Perfect Dark Setup** on the utilities shelf.
2. Select the theme, syntax colors, shortcuts, desktop or utilities shelf.
3. Click **Apply**. If you select both the desktop and shelf, Setup adds the
   shelf set to the Perfect Dark desktop. Expand the shelf dock if collapsed.
4. To undo Setup changes, reopen the tool and click **Revert**. This restores
   all saved choices, including the shelf on its original desktop. Settings
   you changed manually after applying are preserved.

**Refresh** checks for installed files. Setup stores restore information in
`$HOUDINI_USER_PREF_DIR/PerfectDark/setup_state.json`. Desktop and shelf
changes follow Houdini's normal desktop saving behavior.

## File Renamer

Use this tool to rename files from a selected folder with a live preview and
explicit confirmation before any filesystem changes.

1. Click **HOS File Renamer** and select a folder.
2. Set a file filter, such as `*.exr` or `*.exr, *.rat`.
3. Enable **Include subfolders** when recursive scanning is needed.
4. Use **Find text** and **Replace with** for name changes such as
   `file_01.exr` to `banana_01.exr`.
5. Choose **Preserve existing numbers** or **Renumber sequentially**.
6. Choose whether numbers stay in place, move to the beginning, or move to the
   end.
7. Review the preview table, then click **Rename Files** and confirm with
   **Yes**.

The tool uses the last numeric group in a filename when multiple numeric groups
are present. It checks for duplicate or existing target names before renaming
and uses temporary names internally to avoid collisions. **Cancel** and
**Refresh Preview** do not rename files.

If a batch fails, the tool attempts to restore the original names and reports
the location of any file it could not restore.

## RAT File Cleaner

1. Click **HOS RAT File Cleaner**.
2. Select a folder.
3. Review the `.rat` file count, names, and total size.
4. Choose **Delete RAT files** only when the files are disposable.
5. Choose **Cancel** to leave every file untouched.

The first implementation scans only the selected folder. Subfolders are not
scanned.

## EXR File Cleaner

1. Click **HOS EXR File Cleaner**.
2. Select a folder.
3. Review the `.exr` file count, names, and total size.
4. Choose **Delete EXR files** only when the files are disposable.
5. Choose **Cancel** to leave every file untouched.

The first implementation scans only the selected folder. Subfolders are not
scanned. EXR files may be original renders or source assets.

## HDA Spare Parameter Cleaner

Use this tool for the Houdini warning about HDA instances whose parameter
layout was modified through the parameter gear menu.

1. Select the affected HDA instance or instances.
2. Click **HOS HDA Spare Parameter Cleaner**.
3. Review the listed local spare parameters.
4. Confirm only when you intend to mirror Houdini's **Destroy All Spare
   Parameters** action.
5. Use Houdini Undo if you need to restore the change.

The tool skips non-HDA nodes, removes only local spare parameters, and does
not edit the shared HDA definition.

## Keep Last N Backups

Use this manual shelf tool to reduce numbered Houdini backups for the current
scene without permanently deleting them.

1. Save the scene first.
2. Click **HOS Keep Last N Backups**.
3. Choose how many newest backups to keep: `5`, `3`, `2`, `1`, or `0`.
4. Review the exact files listed under **Keep** and **Recycle**.
5. Confirm **Recycle listed backups** only when the preview is correct.

The tool scans only the `backup` folder beside the current scene and matches
that scene's exact stem, numbered `_bak` suffix, and extension. It sorts the
suffix numerically, so `bak100` is newer than `bak9`. Choosing `0` recycles
every matched backup. Files are sent to the Windows Recycle Bin; there is no
permanent-delete fallback and no automatic cleanup on save.

If `HOUDINI_BACKUP_DIR` is configured, the tool reports the alternate location
and stops instead of scanning it. Other scenes, unrelated files, the open scene,
and malformed filenames are ignored.

## Three-Point Aligner

Use this tool to orient and move a mesh from an ordered three-point frame.

1. Go to **Object** level and click **HOS Three-Point Aligner** on the
   **HOS Perfect Dark Utilities** shelf.
2. Select the geometry object to move and press **Enter**.
3. In the geometry viewport, hold **Shift** and pick three points in this
   order:
   - `0` — initial/contact point
   - `1` — forward point
   - `2` — plane-defining point
4. Press **Enter** after selecting the three points.
5. Choose the destination:
   - **Ground Plane** levels the picked plane to world Y and points the picked
     forward direction toward world +Z.
   - **Destination Object** lets you select another geometry object, then
     pick its three destination points in the same `0`, `1`, `2` order while
     holding **Shift**, followed by **Enter**.

The tool creates the result inside the original geometry object:

```text
/obj/<source_object>/HOS_3Point_alignment
/obj/<source_object>/adjustment
```

The **adjustment** Transform SOP starts with an identity transform so you can
make final translation, rotation, or scale tweaks without changing the solved
alignment. The original source SOP remains connected as the input.

For the complete frame behavior and troubleshooting notes, see
`THREE_POINT_ALIGNER.md`.

## Headless Render

Render a saved scene in a separate Hython process while you keep working
in Houdini. The worker loads the saved file and never saves its overrides.
You can close Houdini once the render is running.

All four workflows were tested on Windows with Houdini 22.0.466.

| Workflow | Select in Render node |
|---|---|
| Redshift Classic | Redshift ROP |
| Redshift Solaris | Redshift Solaris asset or USD Render ROP using Redshift |
| Octane Classic | Octane ROP in `/out` for OBJ/SOP scenes |
| Octane Solaris | USD Render ROP connected to Octane settings with **Renderer** set to **Octane** |
| Karma CPU | Karma ROP or USD Render ROP configured for CPU |
| Karma XPU | Karma ROP or USD Render ROP configured for XPU |

For Octane Classic, configure the image filename and format on the ROP.
The worker enables file output and disables MPlay in memory. For Solaris,
select the USD Render ROP. The Octane 1.3 LOP supplies settings and does
not specify a default delegate in the tested setup. Leave the output
override empty to retain the scene's product naming. With a single product,
use an absolute output path after variable expansion, such as a path under
`$HIP/render`. The worker creates the folder and verifies the first image.

Before launching, check that the camera selected on the Octane LOP exists
on the connected stage. A bypassed reference can remove that camera.
If the worker reports a missing camera, choose an available camera or
restore the reference, save the scene and retry. Enable logging to capture
Husk statistics in `startup.log`.

### Launch a render

1. Save your scene and click **HOS Headless Render**. Use **Browse** for
   a trusted external HIP, HIPLC or HIPNC file. Loading scenes in another
   process still runs their scripts. File and renderer licenses must allow the job.
2. Select a **Render node**. The detected renderer appears automatically.
   Use **Refresh** after edits.
   If a Solaris node is missing, check its renderer and RenderSettings
   prim. A settings LOP needs an executable render driver.
3. Optionally override the range and image filename. Use a frame token
   such as `$HIP/render/test.$F4.exr`. Choose a fresh output location.
   Existing images can be overwritten. For USD ROPs, the product preview
   can show an evaluated frame. Multiple products disable the USD ROP override.
   For a quick test, set Start to 1001, End to 1003 and Step to 1.
4. **Validate Job** checks the selected configuration. **Copy Command**
   copies a PowerShell command referencing a project-local JSON file.
   **Launch Render** starts Hython using the current Houdini installation.
   Only the GUI can request a scene save. The worker applies overrides in memory.
5. Each job needs write access beside the selected scene. Check the displayed
   `$HIP/.hos_render/<job>/` directory for `status.json`, `startup.log`
   (captured process output) and the optional `render.log` (worker events).
   When logging is enabled, the console displays worker milestones and
   the detailed renderer output goes to disk. Keep job files until completion.

### Closing Houdini and checking results

**Close Houdini after first frame** defaults off. It requires a new or updated first image
and checks for unsaved changes before requesting window closure. Later
frames can still fail. Automatic closure stays disabled for unresolved product
paths and Redshift outputs with a beauty suffix or mismatched extension.
Keep Houdini open for your first test. Native Solaris ROPs may invoke Husk
internally. The shelf tool launches only Hython. Execution preferences live in
`$HOUDINI_USER_PREF_DIR/PerfectDark/headless_render.json`.

If a job fails, open the displayed job folder and look for the first error
in `startup.log`. If you used **Copy Command**, run the command in PowerShell
to start the job. Copying alone only creates the job file. After the job
finishes, you can remove its folder if you no longer need its logs or command.

## Compatibility note

The current package was tested with Houdini 22.0 using Python 3.13. Other
Houdini Python builds may require a matching `pythonX.Ylibs` directory.
