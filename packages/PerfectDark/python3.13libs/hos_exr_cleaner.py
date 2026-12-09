"""HOS EXR File Cleaner.

Scans one user-selected folder for .exr files, reports the result, and asks
for explicit confirmation before deleting anything. Subfolders are not
scanned by this first implementation.
"""

from pathlib import Path

import hou


_TITLE = "HOS EXR File Cleaner"


def _format_size(byte_count):
    size = float(byte_count)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024.0 or unit == "TB":
            return f"{size:.1f} {unit}" if unit != "B" else f"{int(size)} B"
        size /= 1024.0


def _find_exr_files(folder):
    return sorted(
        (item for item in folder.iterdir() if item.is_file() and item.suffix.lower() == ".exr"),
        key=lambda item: item.name.lower(),
    )


def run():
    """Select a folder, analyze its .exr files, and optionally delete them."""
    selected_path = hou.ui.selectFile(
        title="Select folder to scan for EXR files",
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
        exr_files = _find_exr_files(folder)
    except OSError as error:
        hou.ui.displayMessage(
            f"Could not scan the selected folder:\n\n{folder}\n\n{error}",
            title=_TITLE,
            severity=hou.severityType.Error,
        )
        return

    total_bytes = sum(item.stat().st_size for item in exr_files)
    if not exr_files:
        hou.ui.displayMessage(
            f"No .exr files were found directly inside:\n\n{folder}",
            title=_TITLE,
        )
        return

    preview_limit = 30
    preview = "\n".join(f"- {item.name}" for item in exr_files[:preview_limit])
    if len(exr_files) > preview_limit:
        preview += f"\n- ... and {len(exr_files) - preview_limit} more"

    message = (
        f"Folder:\n{folder}\n\n"
        f"Found {len(exr_files)} .exr file(s) using {_format_size(total_bytes)}.\n\n"
        f"{preview}\n\n"
        "EXR files may be original renders or source assets. Delete only if you are sure they are disposable."
    )
    choice = hou.ui.displayCustomConfirmation(
        message,
        buttons=("Delete EXR files", "Cancel"),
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
    for exr_file in exr_files:
        try:
            exr_file.unlink()
            deleted.append(exr_file.name)
        except OSError as error:
            errors.append(f"{exr_file.name}: {error}")

    result = f"Deleted {len(deleted)} of {len(exr_files)} .exr file(s)."
    if errors:
        result += "\n\nErrors:\n" + "\n".join(errors)
    hou.ui.displayMessage(result, title=_TITLE)
