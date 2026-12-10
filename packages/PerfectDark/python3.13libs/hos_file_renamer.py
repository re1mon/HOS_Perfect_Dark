"""HOS File Renamer preview scanner.

It selects a folder, optionally scans subfolders, sorts files in natural numeric
order, previews sequential names, and asks for confirmation before renaming.
"""

import re
from pathlib import Path

import hou


_TITLE = "HOS File Renamer"
_PREVIEW_LIMIT = 40
_NUMBERED_NAME = re.compile(r"^(.*?)(\d+)(\.[^.]+)?$")


def _natural_key(path):
    """Sort names naturally, so file_2 comes before file_10."""
    parts = re.split(r"(\d+)", path.name.casefold())
    return tuple(int(part) if part.isdigit() else part for part in parts)


def _find_files(folder, recursive):
    """Return files in natural filename order."""
    iterator = folder.rglob("*") if recursive else folder.iterdir()
    return sorted((item for item in iterator if item.is_file()), key=_natural_key)


def _format_preview(files, root):
    lines = []
    for item in files[:_PREVIEW_LIMIT]:
        relative = item.relative_to(root) if item.parent != root else item.name
        lines.append(f"- {relative}")
    if len(files) > _PREVIEW_LIMIT:
        lines.append(f"- ... and {len(files) - _PREVIEW_LIMIT} more")
    return "\n".join(str(line) for line in lines)


def _sequential_name(path, sequence_number, padding=2):
    """Return a numbered replacement name while preserving prefix and suffix."""
    match = _NUMBERED_NAME.match(path.name)
    if not match:
        return path.name
    prefix, _old_number, extension = match.groups()
    extension = extension or ""
    return f"{prefix}{sequence_number:0{padding}d}{extension}"


def _format_rename_preview(files, root):
    """Build a read-only preview for sequentially renaming numbered files."""
    lines = []
    sequence_number = 1
    for item in files:
        new_name = _sequential_name(item, sequence_number)
        relative = item.relative_to(root) if item.parent != root else Path(item.name)
        new_relative = relative.with_name(new_name)
        if new_name != item.name:
            lines.append(f"- {relative}  ->  {new_relative}")
            sequence_number += 1
        else:
            lines.append(f"- {relative}  (unchanged: no numeric suffix)")
        if len(lines) == _PREVIEW_LIMIT:
            break
    if len(files) > _PREVIEW_LIMIT:
        lines.append(f"- ... and {len(files) - _PREVIEW_LIMIT} more")
    return "\n".join(str(line) for line in lines)


def _build_rename_pairs(files):
    """Return source/target pairs for numbered files in scan order."""
    pairs = []
    sequence_number = 1
    for item in files:
        new_name = _sequential_name(item, sequence_number)
        if new_name != item.name:
            pairs.append((item, item.with_name(new_name)))
            sequence_number += 1
    return pairs


def _rename_pairs(pairs):
    """Rename pairs through temporary names to avoid collisions."""
    targets = [target for _source, target in pairs]
    source_set = {source for source, _target in pairs}
    if len(set(targets)) != len(targets):
        return [], ["Two files would receive the same target name."]

    conflicts = [target for target in targets if target.exists() and target not in source_set]
    if conflicts:
        details = "\n".join(str(path) for path in conflicts)
        return [], [f"Target files already exist:\n{details}"]

    temporary_pairs = []
    completed = []
    try:
        for index, (source, target) in enumerate(pairs):
            temporary = source.with_name(f".__hos_rename_tmp_{index}__{source.name}")
            while temporary.exists():
                index += 1
                temporary = source.with_name(f".__hos_rename_tmp_{index}__{source.name}")
            source.rename(temporary)
            temporary_pairs.append((temporary, target, source))

        for temporary, target, source in temporary_pairs:
            temporary.rename(target)
            completed.append((source, target))
    except OSError as error:
        errors = [str(error)]
        for temporary, target, source in reversed(temporary_pairs):
            try:
                if target.exists():
                    target.rename(source)
                elif temporary.exists():
                    temporary.rename(source)
            except OSError as restore_error:
                errors.append(f"Could not restore {source}: {restore_error}")
        return completed, errors

    return completed, []


def run():
    """Select a folder and show the read-only rename ordering preview."""
    selected_path = hou.ui.selectFile(
        title="Select folder for HOS File Renamer",
        file_type=hou.fileType.Directory,
    )
    if not selected_path:
        return

    folder = Path(selected_path)
    if not folder.is_dir():
        hou.ui.displayMessage(
            f"The selected path is not a folder:\n\n{folder}",
            title=_TITLE,
            severity=hou.severityType.Error,
        )
        return

    recursive_choice = hou.ui.displayCustomConfirmation(
        "Should the scan include subfolders?",
        buttons=("Include subfolders", "Current folder only", "Cancel"),
        default_choice=1,
        close_choice=2,
        title=_TITLE,
    )
    if recursive_choice == 2:
        return

    recursive = recursive_choice == 0
    try:
        files = _find_files(folder, recursive)
    except OSError as error:
        hou.ui.displayMessage(
            f"Could not scan the selected folder:\n\n{folder}\n\n{error}",
            title=_TITLE,
            severity=hou.severityType.Error,
        )
        return

    if not files:
        scope = "folder and subfolders" if recursive else "folder"
        hou.ui.displayMessage(
            f"No files were found in the selected {scope}:\n\n{folder}",
            title=_TITLE,
        )
        return

    scope = "including subfolders" if recursive else "current folder only"
    message = (
        f"Folder:\n{folder}\n\n"
        f"Scope: {scope}\n"
        f"Found {len(files)} file(s).\n\n"
        "Natural scan order:\n"
        f"{_format_preview(files, folder)}\n\n"
        "Sequential rename preview:\n"
        f"{_format_rename_preview(files, folder)}\n\n"
        "Review the changes carefully. Files will not be renamed until you confirm."
    )
    choice = hou.ui.displayCustomConfirmation(
        message,
        buttons=("Rename files", "Cancel"),
        severity=hou.severityType.Warning,
        default_choice=1,
        close_choice=1,
        title=_TITLE,
    )
    if choice != 0:
        hou.ui.displayMessage("No files were renamed.", title=_TITLE)
        return

    pairs = _build_rename_pairs(files)
    if not pairs:
        hou.ui.displayMessage(
            "No files with numeric suffixes require renaming.",
            title=_TITLE,
        )
        return

    renamed, errors = _rename_pairs(pairs)
    result = f"Renamed {len(renamed)} file(s)."
    if errors:
        result += "\n\nErrors:\n" + "\n".join(errors)
    hou.ui.displayMessage(result, title=_TITLE)
