# Perfect Dark Utilities

The utilities are available from the **HOS Perfect Dark Utilities** shelf.
All utility buttons use the HOS tool-specific icons.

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

## Compatibility note

The current package was tested with Houdini 22.0 using Python 3.13. Other
Houdini Python builds may require a matching `pythonX.Ylibs` directory.
