# Changelog

All notable changes to Perfect Dark are documented here.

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

## [Unreleased]

Future changes will be listed here.
