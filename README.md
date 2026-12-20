# HOS — Perfect Dark

![HOS Perfect Dark workspace preview](perfect_dark_preview.png)

Perfect Dark is a Houdini workspace customization and productivity package from Houdini Oversimplified (HOS).

It combines:

- UI and syntax color themes.
- A custom desktop layout.
- Keyboard shortcuts.
- HOS utility shelves and tools.
- File renaming, backup management, and lightweight production cleanup utilities.

## Installation methods

### Method A — Release ZIP

This is the recommended method for regular users.

1. Download `HOS_Perfect_Dark_v2.3.0.zip` from the [v2.3.0 release](https://github.com/re1mon/HOS_Perfect_Dark/releases/tag/v2.3.0). Choose the packaged ZIP under **Assets**.
2. Extract its `packages` folder.
3. Open Houdini's user package directory:

   ```text
   $HOUDINI_USER_PREF_DIR/packages
   ```

   On Windows, this is commonly:

   ```text
   %USERPROFILE%\Documents\houdini22.0\packages
   ```

4. Copy both items into that directory:

   ```text
   packages\PerfectDark.json
   packages\PerfectDark\
   ```

5. Restart Houdini.
6. Use the Package Browser to confirm that `PerfectDark.json` is loaded.

The release payload is only:

```text
packages\PerfectDark.json
packages\PerfectDark\
```

### Method B — Git development checkout

This method is for contributors and advanced users who want updates through
`git pull`.

1. Clone the repository anywhere, for example:

   ```text
   D:\Tools\HOS_Perfect_Dark\
   ```

2. Copy `PerfectDark_DEV.example.json` from the repository and edit its
   `hpath` to the actual clone location. For example:

   ```json
   {
       "enable": true,
       "hpath": "D:/Tools/HOS_Perfect_Dark/packages/PerfectDark"
   }
   ```

3. Save the edited file inside Houdini's user `packages` directory as:

   ```text
   PerfectDark_DEV.json
   ```

4. Restart Houdini or reload the package.
5. Pull updates into the checkout when needed:

   ```text
   git pull
   ```

6. Restart Houdini or reload the package again to load the updated files.

The pointer path must use the user's actual clone location. The tracked
`PerfectDark_DEV.example.json` is intentionally a template and must be edited
before use. The local `PerfectDark_DEV.json` remains machine-specific and is
ignored by Git.

Do not use the Git `main` branch as a stable production dependency unless the
checkout is pinned to a tested commit or release tag.

## Requirements

- Houdini 22.0.
- Windows, Linux, or macOS package installation supported by Houdini.
- The current utility modules were tested with Houdini 22.0 Python 3.13 on Windows.

Other Houdini Python builds may require a matching `pythonX.Ylibs` directory.

## Enabling Perfect Dark components

For quick setup, enable **HOS Perfect Dark Utilities** from the shelf-set menu.
Open **HOS Perfect Dark Setup**, select the components you want and click
**Apply**. Reopen Setup and click **Revert** to restore the previous settings.
You can also configure each component manually below.

After installation, components can be enabled independently. This lets users
keep only the parts they want.

### Confirm the package

Open the Package Browser and confirm that `PerfectDark.json` is loaded and
enabled. If the package is disabled, activate it and reload the package.

### UI theme

1. Open **Edit → Color Theme**.
2. Select `re1mon_PerfectDark`.
3. Use **Preview** to inspect it.
4. Click **Accept** to apply it.

### Syntax colors

1. Open **Edit → Syntax Highlighting**.
2. Select `re1mon_syntax_colors`.
3. Click **Apply** or **Accept**.

### Desktop layout

1. Open Houdini's desktop selector.
2. Choose `Perfect_Dark`.

### Keyboard shortcuts

1. Open **Edit → Hotkeys**.
2. Open the **Keymap** menu.
3. Select `re1mon_perfectdark_shortcuts`.

Houdini may persist a selected keymap as a user preference. Deactivating the
package may therefore leave the keymap available until it is changed manually.

### Utilities shelf

1. Open the shelf-set menu on the shelf toolbar.
2. Enable **HOS Perfect Dark Utilities**.
3. Use the utility buttons as described in
   [`packages/PerfectDark/UTILITIES.md`](packages/PerfectDark/UTILITIES.md).

The package can be enabled without enabling every optional component.

## Utilities

Enable the **HOS Perfect Dark Utilities** shelf to access:

- **HOS RAT File Cleaner** — scans the selected folder for `.rat` files and asks for confirmation before deletion.
- **HOS EXR File Cleaner** — scans the selected folder for `.exr` files and asks for confirmation before deletion.
- **HOS File Renamer** — previews and safely applies find/replace, sequential numbering, number preservation, number repositioning, recursive scanning, and collision checks.
- **HOS Keep Last N Backups** — previews numbered backups of the current saved scene and sends older matches to the Windows Recycle Bin.
- **HOS HDA Spare Parameter Cleaner** — repairs selected HDA instances with local parameter-layout modifications by removing local spare parameters after confirmation.
- **HOS Path Validator** — reports the status of external file references on selected nodes without modifying them.
![HOS Three-Point Aligner demonstration](docs/media/hos_three_point_aligner.gif)

- **HOS Three-Point Aligner** — orients and moves geometry from ordered three-point frames, either onto the ground plane or another object.
- **[HOS Headless Render](packages/PerfectDark/UTILITIES.md#headless-render)** — render a saved scene in a separate Hython process on Windows. Select a render node to detect Redshift Classic, Redshift Solaris, Karma CPU or Karma XPU. Optional frame and output overrides apply only to the render job.
- **HOS Perfect Dark Documentation** — opens the complete utilities guide.

The RAT and EXR cleaners scan only the selected folder by default. They do not scan subfolders. The HDA cleaner does not edit the shared HDA definition and supports Houdini Undo. The File Renamer always previews changes and requires explicit confirmation before renaming. The Keep Last N Backups tool matches only the current scene's exact numbered backups, uses numeric suffix ordering, and sends files to the Windows Recycle Bin without a permanent-delete fallback. The Three-Point Aligner keeps the original source SOP and creates an editable `adjustment` Transform SOP.

Read the package guide at [`packages/PerfectDark/UTILITIES.md`](packages/PerfectDark/UTILITIES.md).

## Removing the package

1. Deactivate `PerfectDark.json` in Houdini's Package Browser.
2. Close Houdini.
3. Remove the `PerfectDark.json` file and `PerfectDark` folder from the Houdini packages directory.

Houdini may retain separately selected preferences, such as a custom keymap. These may require manual restoration.

## HOS resources

[HOS knowledge base and resources](https://volcano-jar-f61.notion.site/HOUDINI-OVER-SIMPLIFIED-HOS-3ad392019a5e80a48678e81cb47dfbd3)

Instagram: [@re1mon](https://instagram.com/re1mon/)  
X: [@GerardoJustel](https://x.com/GerardoJustel/)  
LinkedIn: [Gerardo Justel](https://linkedin.com/in/gerardo-justel-ochandorena-a5b17575/)

## Project status

Package validation and the utilities, including the File Renamer, Keep Last N Backups, and Three-Point Aligner, have been tested incrementally in Houdini 22.0. Compatibility with other Houdini versions remains unverified. The latest release is available from the GitHub Releases page.

## License

This project is released under the [MIT License](LICENSE).
