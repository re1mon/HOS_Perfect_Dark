# Perfect Dark Utilities

The utilities are available from the **HOS Perfect Dark Utilities** shelf.
All utility buttons use the HOS tool-specific icons.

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
