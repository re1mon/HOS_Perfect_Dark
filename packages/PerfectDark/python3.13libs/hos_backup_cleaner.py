"""HOS Keep Last N Backups.

Manually previews and recycles older numbered Houdini backups for the current
saved scene. The tool never runs automatically when a scene is saved.
"""

import ctypes
import os
import re
from pathlib import Path

import hou


_TITLE = "HOS Keep Last N Backups"
_KEEP_CHOICES = ("5", "3", "2", "1", "0")


def _backup_pattern(scene_path):
    """Return the exact case-insensitive pattern for one scene's backups."""
    return re.compile(
        rf"^{re.escape(scene_path.stem)}_bak(?P<number>\d+)"
        rf"{re.escape(scene_path.suffix)}$",
        re.IGNORECASE,
    )


def _find_backups(scene_path, backup_dir):
    """Return (suffix number, path) pairs, highest suffix first."""
    pattern = _backup_pattern(scene_path)
    matches = []
    for path in backup_dir.iterdir():
        if not path.is_file():
            continue
        match = pattern.fullmatch(path.name)
        if match:
            matches.append((int(match.group("number")), path))
    return sorted(matches, key=lambda item: item[0], reverse=True)


def _recycle_file(path):
    """Move one file to the Windows Recycle Bin without a delete fallback."""
    if os.name != "nt":
        return False, "The Windows Recycle Bin is unavailable on this platform."

    class _ShFileOpStruct(ctypes.Structure):
        _fields_ = (
            ("hWnd", ctypes.c_void_p),
            ("wFunc", ctypes.c_uint),
            ("pFrom", ctypes.c_wchar_p),
            ("pTo", ctypes.c_wchar_p),
            ("fFlags", ctypes.c_uint16),
            ("fAnyOperationsAborted", ctypes.c_int),
            ("hNameMappings", ctypes.c_void_p),
            ("lpszProgressTitle", ctypes.c_wchar_p),
        )

    source_buffer = ctypes.create_unicode_buffer(str(path.resolve()) + "\0\0")
    operation = _ShFileOpStruct(
        hWnd=None,
        wFunc=0x0003,  # FO_DELETE
        pFrom=ctypes.cast(source_buffer, ctypes.c_wchar_p),
        pTo=None,
        fFlags=0x0040 | 0x0010 | 0x0400 | 0x0004,
        # FOF_ALLOWUNDO, FOF_NOCONFIRMATION, FOF_NOERRORUI, FOF_SILENT
        fAnyOperationsAborted=False,
        hNameMappings=None,
        lpszProgressTitle=None,
    )
    result = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(operation))
    if result != 0:
        return False, f"Windows Recycle Bin error code {result}."
    if operation.fAnyOperationsAborted:
        return False, "The recycle operation was aborted."
    return True, ""


def _show_message(message, severity=None):
    kwargs = {"title": _TITLE}
    if severity is not None:
        kwargs["severity"] = severity
    hou.ui.displayMessage(message, **kwargs)


def run():
    """Preview and optionally recycle older backups of the current scene."""
    scene_text = hou.hipFile.path()
    if not scene_text or not Path(scene_text).is_file():
        _show_message(
            "Save the current Houdini scene first.\n\n"
            "This shelf tool only operates on a saved scene.",
            hou.severityType.Warning,
        )
        return

    scene_path = Path(scene_text)
    configured_dir = hou.getenv("HOUDINI_BACKUP_DIR") or os.environ.get(
        "HOUDINI_BACKUP_DIR", ""
    )
    if configured_dir:
        _show_message(
            "Houdini is configured to write numbered backups elsewhere:\n\n"
            f"{configured_dir}\n\n"
            "This v1 tool only scans the backup folder beside the scene, so no "
            "files were inspected or changed.",
            hou.severityType.Warning,
        )
        return

    backup_dir = scene_path.parent / "backup"
    if not backup_dir.is_dir():
        _show_message(
            f"No backup folder was found beside the scene:\n\n{backup_dir}",
            hou.severityType.Warning,
        )
        return

    choice = hou.ui.selectFromList(
        _KEEP_CHOICES,
        exclusive=True,
        default_choices=(0,),
        title=_TITLE,
        message="How many newest numbered backups should be kept?",
        column_header="Keep last",
    )
    if not choice:
        return
    keep_count = int(_KEEP_CHOICES[choice[0]])

    try:
        backups = _find_backups(scene_path, backup_dir)
    except OSError as error:
        _show_message(
            f"Could not scan the backup folder:\n\n{backup_dir}\n\n{error}",
            hou.severityType.Error,
        )
        return

    keep = backups[:keep_count]
    recycle = backups[keep_count:]
    if not recycle:
        _show_message(
            f"Scene:\n{scene_path}\n\n"
            f"Backup folder:\n{backup_dir}\n\n"
            f"Found {len(backups)} eligible backup(s). Nothing would be recycled "
            f"when keeping the newest {keep_count}.",
        )
        return

    keep_lines = "\n".join(f"- {path.name}" for _number, path in keep) or "- (none)"
    recycle_lines = "\n".join(f"- {path.name}" for _number, path in recycle)
    zero_note = "\n\nKeeping 0 recycles every matched backup for this scene." if keep_count == 0 else ""
    preview = (
        f"Scene:\n{scene_path}\n\n"
        f"Backup folder:\n{backup_dir}\n\n"
        f"Keep ({len(keep)}):\n{keep_lines}\n\n"
        f"Recycle to the Windows Recycle Bin ({len(recycle)}):\n{recycle_lines}"
        f"{zero_note}\n\n"
        "Only these exact numbered backups will be processed."
    )
    confirmed = hou.ui.displayCustomConfirmation(
        preview,
        buttons=("Recycle listed backups", "Cancel"),
        severity=hou.severityType.Warning,
        default_choice=1,
        close_choice=1,
        title=_TITLE,
    )
    if confirmed != 0:
        _show_message("No backups were recycled.")
        return

    recycled = []
    errors = []
    for _number, path in recycle:
        success, error = _recycle_file(path)
        if success:
            recycled.append(path.name)
        else:
            errors.append(f"{path.name}: {error}")

    result = f"Recycled {len(recycled)} of {len(recycle)} backup(s)."
    if errors:
        result += "\n\nNothing was permanently deleted. Failures:\n" + "\n".join(errors)
    _show_message(result)
