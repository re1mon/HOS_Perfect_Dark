"""HOS RAT File Cleaner.

Scans one user-selected folder for .rat files, reports the result, and asks
for explicit confirmation before deleting anything. Subfolders are not
scanned by this first implementation.
"""

from pathlib import Path

import hou


_TITLE = "HOS RAT File Cleaner"


def _format_size(byte_count):
    """Return a compact human-readable size."""
    size = float(byte_count)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024.0 or unit == "TB":
            return f"{size:.1f} {unit}" if unit != "B" else f"{int(size)} B"
        size /= 1024.0


def _find_rat_files(folder):
    """Return .rat files directly inside folder, case-insensitively."""
    return sorted(
        (item for item in folder.iterdir() if item.is_file() and item.suffix.lower() == ".rat"),
        key=lambda item: item.name.lower(),
    )


def run():
    """Select a folder, analyze its .rat files, and optionally delete them."""
    selected_path = hou.ui.selectFile(
        title="Select folder to scan for RAT files",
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

    try:
        rat_files = _find_rat_files(folder)
    except OSError as error:
        hou.ui.displayMessage(
            f"Could not scan the selected folder:\n\n{folder}\n\n{error}",
            title=_TITLE,
            severity=hou.severityType.Error,
        )
        return

    total_bytes = sum(item.stat().st_size for item in rat_files)
    if not rat_files:
        hou.ui.displayMessage(
            f"No .rat files were found directly inside:\n\n{folder}",
            title=_TITLE,
        )
        return

    preview_limit = 30
    preview = "\n".join(f"- {item.name}" for item in rat_files[:preview_limit])
    if len(rat_files) > preview_limit:
        preview += f"\n- ... and {len(rat_files) - preview_limit} more"

    message = (
        f"Folder:\n{folder}\n\n"
        f"Found {len(rat_files)} .rat file(s) using {_format_size(total_bytes)}.\n\n"
        f"{preview}\n\n"
        "RAT files may be original assets. Delete only if you are sure they are disposable."
    )
    choice = hou.ui.displayCustomConfirmation(
        message,
        buttons=("Delete RAT files", "Cancel"),
        severity=hou.severityType.Warning,
        default_choice=1,
        close_choice=1,
        title=_TITLE,
    )
    if choice != 0:
        hou.ui.displayMessage("No files were deleted.", title=_TITLE)
        return

    deleted = []
    errors = []
    for rat_file in rat_files:
        try:
            rat_file.unlink()
            deleted.append(rat_file.name)
        except OSError as error:
            errors.append(f"{rat_file.name}: {error}")

    result = f"Deleted {len(deleted)} of {len(rat_files)} .rat file(s)."
    if errors:
        result += "\n\nErrors:\n" + "\n".join(errors)
    hou.ui.displayMessage(result, title=_TITLE)
