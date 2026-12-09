# Changelog

All notable changes to Perfect Dark are documented here.

## [Unreleased]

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
- HOS tool-specific icons with a consistent flat technical aesthetic.
- Development package descriptor for direct loading from the project checkout.
- Incremental Phase 01 and Phase 02 test reports under `tests/reports/`.

### Notes

- RAT and EXR scanning is non-recursive by default.
- The HDA cleaner removes local spare parameters only; it does not edit shared HDA definitions.
- The current tested Houdini build uses Python 3.13.
- Public release packaging and compatibility testing for other Houdini versions remain in progress.
