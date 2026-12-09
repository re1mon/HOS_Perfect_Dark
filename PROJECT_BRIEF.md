# HOS — PERFECT DARK

## 01 — Project Overview

**Brand:** Houdini Oversimplified (HOS)  
**Product:** Perfect Dark  
**Current version:** 1.02  
**Target version:** 2.0  
**Target software:** Houdini 22.0  
**Distribution:** GitHub

Perfect Dark is evolving from a Houdini color theme into a modular workspace customization and productivity package.

The objective is to improve the everyday Houdini experience through visual customization, workspace organization, keyboard shortcuts and lightweight productivity utilities.

**More than a color theme.**

---

## 02 — Core Components

### Appearance
- UI color theme.
- Syntax color palette.
- Improved visual hierarchy.

### Workspace
- Custom desktop layouts.
- Pane configurations.
- Workspace presets.

### Shortcuts
- Custom keyboard shortcuts.
- Update mode controls.
- Parameter editing shortcuts.
- Network Editor shortcuts.

### Utilities
- Cleanup and maintenance.
- Inspection and diagnostics.
- File and path management.
- Workflow and productivity.

---

## 03 — Package Architecture

Perfect Dark should be distributed using Houdini's native package system.

The proposed installation structure is:

```text
houdini22.0/
└── packages/
    ├── PerfectDark.json
    └── PerfectDark/
        ├── config/
        │   ├── Themes/
        │   └── ColorSchemes/
        ├── desktop/
        ├── toolbar/
        ├── python/
        ├── icons/
        └── hotkeys/
```

Proposed package configuration:

```json
{
    "enable": true,
    "hpath": "$HOUDINI_PACKAGE_PATH/PerfectDark"
}
```

The structure and configuration must be validated before implementation.

Python module directories must follow Houdini's supported import conventions.

---

## 04 — Distribution Philosophy

The intended installation process is:

1. Download Perfect Dark from GitHub.
2. Extract the JSON file and PerfectDark folder into the Houdini packages directory.
3. Restart Houdini.
4. Activate the desired components.

### Requirements

- Self-contained.
- Portable.
- No hardcoded paths.
- No external dependencies.
- No installer unless strictly necessary.
- No unnecessary modification of existing preferences.
- Easy updates and uninstallation.
- Individual components should remain optional.
- Existing user configurations must be preserved.

Removing the package should remove its registered resources. Separately imported preferences may require manual restoration.

---

## 05 — Existing Resources

The current Perfect Dark release includes:

- `re1mon_perfectdark.theme.json`
- `Default.colors.json`
- `re1mon_perfectdark_shorcuts.keymap2`

Custom desktop layouts are also available from the project owner and must be integrated.

Existing documentation:

https://volcano-jar-f61.notion.site/Perfect-Dark-v1-02-Houdini-22-Color-Theme-3bb392019a5e80e6b477d906935bae75

---

## 06 — Utility Backlog

### Cleanup & Maintenance

**Spare Parameter Cleaner**

- Detect local spare parameters.
- Display affected parameters.
- Request confirmation before removal.
- Preserve the shared HDA definition.
- Support undo where applicable.

**RAT File Cleaner**

- Select a directory.
- Find `.rat` files.
- Optional recursive search, disabled by default.
- Display file count and total disk usage.
- Request confirmation before deletion.
- Warn that RAT files may be original assets.
- Report deleted files and errors.

### Inspection & Diagnostics

**Attribute Inspector**

Inspect geometry attribute names, classes, data types and values.

**HDA Inspector**

Inspect digital asset definitions, versions, instances and local parameter differences.

**USD Inspector**

Inspect USD prims, properties and metadata.

### File & Path Management

**Path Validator**

Detect broken external file references.

**Cache Inspector**

Inspect cache sequences, missing frames, disk usage and incomplete caches.

Additional utilities may be introduced based on real production problems.

---

## 07 — Development Principles

- Solve specific, practical problems.
- Keep tools lightweight and modular.
- Prefer native Houdini functionality.
- Avoid unnecessary dependencies.
- Verify Houdini Python APIs before implementation.
- Preview destructive operations.
- Require explicit confirmation before deletion.
- Provide meaningful feedback and error reporting.
- Maintain Houdini Indie compatibility.
- Document limitations and tested versions.
- Avoid duplicating native Houdini tools without a clear benefit.

---

## 08 — Development Roadmap

### Phase 01 — Package Validation

- [ ] Create the package directory structure.
- [ ] Verify package JSON discovery.
- [ ] Test UI color theme discovery.
- [ ] Test syntax color palette discovery.
- [ ] Test desktop layout discovery.
- [ ] Test keyboard shortcut discovery and activation.
- [ ] Test shelf tool discovery.
- [ ] Test Python module imports.
- [ ] Test custom icon discovery.
- [ ] Verify package removal and preference restoration.

Each component must be tested independently.

Do not assume that every configuration resource supports package-based discovery.

### Phase 02 — Initial Utilities

- [ ] Create the Perfect Dark Utilities shelf.
- [ ] Implement Spare Parameter Cleaner.
- [ ] Implement RAT File Cleaner.
- [ ] Test safety mechanisms.
- [ ] Document both utilities.

### Phase 03 — GitHub Distribution

- [ ] Establish repository structure.
- [ ] Create README.md.
- [ ] Create CHANGELOG.md.
- [ ] Select an appropriate license.
- [ ] Create installation documentation.
- [ ] Test clean installation.
- [ ] Test updates.
- [ ] Test uninstallation.
- [ ] Inspect distributed files for personal paths and metadata.
- [ ] Publish a versioned ZIP release.

### Phase 04 — Expansion

- [ ] Attribute Inspector.
- [ ] Path Validator.
- [ ] Cache Inspector.
- [ ] HDA Inspector.
- [ ] USD Inspector.

---

## 09 — Current Technical Status

### Established

- Perfect Dark v1.02 already exists.
- UI theme, syntax colors and shortcuts have previously been distributed.
- The spare parameter removal command has been tested in Houdini.
- A prototype Spare Parameter Cleaner script exists.

### Not Yet Verified

- Package-based UI theme discovery.
- Package-based syntax color discovery.
- Package-based desktop layout discovery.
- Package-based hotkey discovery.
- Complete package installation and removal.
- Full Spare Parameter Cleaner shelf implementation.
- RAT File Cleaner implementation.
- Compatibility with other Houdini versions.

---

## 10 — Instructions for Development Assistant

Act as an experienced Houdini and Python technical development assistant.

- Work incrementally.
- Provide clear, step-by-step instructions.
- Focus on one development task at a time.
- Do not invent Houdini APIs or functionality.
- Distinguish verified behavior from assumptions.
- Explain important technical decisions.
- Request approval before major architectural changes.
- Do not modify existing Houdini preferences without approval.
- Do not publish anything externally without approval.
- Maintain documentation alongside implementation.
- Prioritize simplicity, portability and maintainability.

---

## 11 — Immediate Next Task

**TEST 01 — Native Houdini Package Discovery**

Create a minimal Perfect Dark package containing only the existing UI color theme.

Verify whether Houdini 22 can discover the theme through the package search path without copying it directly into the user's configuration directory.

Record the result before proceeding to the next component.

Do not begin developing additional utilities until the package foundation has been validated.