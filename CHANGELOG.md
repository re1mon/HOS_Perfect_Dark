# Changelog

All notable changes to Perfect Dark are documented here.

## [2.4.0] — 2026-12-22

### Added

- HOS Headless Render detects Octane Classic ROPs for OBJ/SOP scenes and
  USD Render ROPs using Octane in Solaris. Both workflows were tested on
  Windows with Houdini 22.0.466 and Octane 2027.1.
- Octane Solaris jobs check the selected camera before starting Husk.
  If the camera is missing, the error lists available stage cameras.

### Fixed

- For a single Octane Solaris product with no output override, the worker
  creates the output directory and checks that the first image was written.
  Missing output now reports an error. Logging includes Husk render statistics
  when the USD Render ROP's verbosity was previously off.

## [2.3.0] — 2026-12-20

### Added

- **[HOS Headless Render](packages/PerfectDark/UTILITIES.md#headless-render)**
  launches an independent Hython process from the Utilities shelf on Windows.
  Browse to a saved HIP, HIPLC or HIPNC file without replacing the open scene,
  or render the current scene after saving changes.
- Select a render node to detect Redshift Classic, Redshift Solaris, Karma CPU
  or Karma XPU. The Solaris Redshift asset appears directly in the node list.
- Override the frame range, increment and output path for a single job.
  The worker applies overrides in memory and leaves the saved scene unchanged.
- Validate a job, copy its PowerShell command or launch it with an optional
  console and render log. Job files and logs live under `$HIP/.hos_render/`.
- Optionally close Houdini after verifying the first image. Automatic closure
  defaults to off and skips scenes with unsaved changes.
- **HOS Perfect Dark Setup** lets you apply the theme, syntax colors, shortcuts,
  desktop and shelf independently. Revert restores previous settings while
  preserving later manual changes.

### Changed

- Added a [Three-Point Aligner demonstration](docs/media/hos_three_point_aligner.gif)
  to the README.

### Fixed

- File Renamer can recover from interrupted filename swaps and rename chains.
- Headless Render retries status updates when Windows locks the file.
  A failed frame progress update no longer interrupts the render sequence.

### Validation

- Tested all four Headless Render workflows on Windows with Houdini 22.0.466.

## [2.2.0] — 2026-12-10

### Added

- HOS Three-Point Aligner for orienting geometry from ordered three-point
  source and destination frames.
- Ground alignment mode that levels the picked plane to world Y and maps the
  picked forward direction to world +Z.
- Source-object alignment and an `adjustment` Transform SOP for final tweaks.
- Flat 2D Three-Point Aligner and Documentation shelf icons.
- First-positioned HOS Perfect Dark Documentation shelf button that opens the
  complete `UTILITIES.md` guide.
- Three-Point Aligner usage documentation in the package guide and utilities
  reference.
- Manual Keep Last N Backups shelf tool with numeric `_bak` ordering, preview,
  confirmation, and Windows Recycle Bin handling.

## [2.1.0] — 2026-12-10

### Added

- HOS File Renamer with a Houdini-style preview dialog for selected folders.
- Optional recursive scanning and comma-separated filename filters.
- Find/replace controls with prefix and suffix support.
- Preserve-existing-number and sequential-renumber modes.
- Number placement controls for keeping numbers in place or moving them to the beginning or end.
- Collision validation, explicit Yes/No confirmation, and temporary-name renaming safeguards.
- File Renamer shelf icon and end-user documentation.

### Validation

- Tested with dummy files covering numbering gaps, leading numbers, recursive scanning, find/replace, cancellation, refresh, and collision detection.

## [2.0.0] — 2026-12-09

### Added

- Native Houdini package structure with a package descriptor and self-contained resource folder.
- Perfect Dark UI theme discovery for Houdini 22.0.
- Syntax color scheme discovery.
- Custom desktop layout discovery.
- Keyboard shortcut discovery and activation.
- HOS Perfect Dark Utilities shelf.
- RAT File Cleaner with folder analysis, size reporting, confirmation, and error reporting.
- EXR File Cleaner with folder analysis, size reporting, confirmation, and error reporting.
- HDA Spare Parameter Cleaner for selected HDA instances with local parameter-layout modifications.
- Path Validator for selected nodes with read-only external path status reporting.
- HOS tool-specific icons with a consistent flat technical aesthetic.
- Development package descriptor for direct loading from the project checkout.
- Incremental Phase 01 and Phase 02 validation during development.

### Notes

- RAT and EXR scanning is non-recursive by default.
- The HDA cleaner removes local spare parameters only; it does not edit shared HDA definitions.
- The current tested Houdini build uses Python 3.13.
- The release payload was tested with Houdini 22.0; compatibility with other Houdini versions remains unverified.
