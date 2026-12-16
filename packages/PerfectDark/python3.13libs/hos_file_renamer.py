"""HOS File Renamer.

Batch-renames files with a Houdini-style Qt dialog. The tool previews every
change, validates collisions, and uses temporary names during the rename.
"""

import fnmatch
import re
from pathlib import Path
from uuid import uuid4

import hou


try:
    from PySide6 import QtCore, QtWidgets
except ImportError:
    QtCore = None
    QtWidgets = None


_TITLE = "HOS File Renamer"
_NUMBER_TOKEN = re.compile(r"\d+")


def _natural_key(path):
    parts = re.split(r"(\d+)", path.name.casefold())
    return tuple(int(part) if part.isdigit() else part for part in parts)


def _matches_filter(path, patterns):
    return any(fnmatch.fnmatch(path.name.casefold(), pattern) for pattern in patterns)


def _find_files(folder, recursive, filter_text):
    patterns = [item.strip().casefold() for item in filter_text.split(",") if item.strip()]
    patterns = patterns or ["*"]
    iterator = folder.rglob("*") if recursive else folder.iterdir()
    return sorted(
        (item for item in iterator if item.is_file() and _matches_filter(item, patterns)),
        key=_natural_key,
    )


def _numbered_name(path):
    """Return the last numeric group in the filename stem."""
    matches = list(_NUMBER_TOKEN.finditer(path.stem))
    return matches[-1] if matches else None


def _make_target(
    path,
    sequence,
    padding,
    prefix,
    suffix,
    find_text,
    replace_text,
    number_mode,
    number_position,
):
    match = _numbered_name(path)
    stem = path.stem
    if match:
        original_number = match.group(0)
        text_without_number = stem[: match.start()] + stem[match.end() :]
    else:
        original_number = ""
        text_without_number = stem
    if find_text:
        text_without_number = text_without_number.replace(find_text, replace_text)
    number = (
        original_number
        if number_mode == "Preserve existing numbers"
        else f"{sequence:0{padding}d}"
    )
    if number_position == "Move number to beginning":
        text_without_number = text_without_number.strip("_")
        separator = "_" if text_without_number else ""
        new_stem = f"{prefix}{number}{separator}{text_without_number}{suffix}"
    elif number_position == "Move number to end":
        text_without_number = text_without_number.strip("_")
        separator = "_" if text_without_number else ""
        new_stem = f"{prefix}{text_without_number}{suffix}{separator}{number}"
    elif match:
        transformed = text_without_number
        insert_at = match.start()
        new_stem = f"{prefix}{transformed[:insert_at]}{number}{transformed[insert_at:]}{suffix}"
    else:
        new_stem = f"{prefix}{text_without_number}{suffix}{number}"
    return path.with_name(f"{new_stem}{path.suffix}")


def _build_pairs(
    files,
    start,
    padding,
    increment,
    prefix,
    suffix,
    find_text,
    replace_text,
    number_mode,
    number_position,
    numbered_only,
):
    pairs = []
    sequence = start
    skipped = 0
    for path in files:
        if numbered_only and _numbered_name(path) is None:
            skipped += 1
            continue
        target = _make_target(
            path,
            sequence,
            padding,
            prefix,
            suffix,
            find_text,
            replace_text,
            number_mode,
            number_position,
        )
        if target.name != path.name:
            pairs.append((path, target))
        sequence += increment
    return pairs, skipped


def _validate_pairs(pairs):
    targets = [target for _source, target in pairs]
    if len(set(targets)) != len(targets):
        return ["Two or more files would receive the same target name."]
    sources = {source for source, _target in pairs}
    conflicts = [target for target in targets if _exists(target) and target not in sources]
    if conflicts:
        return ["Target files already exist:\n" + "\n".join(str(path) for path in conflicts)]
    return []


def _exists(path):
    return path.exists() or path.is_symlink()


def _move(source, target):
    if _exists(target):
        raise FileExistsError(f"Destination is occupied: {target}")
    source.rename(target)


def _rename_pairs(pairs):
    errors = _validate_pairs(pairs)
    if errors:
        return [], errors

    staged = []
    finalized = []
    targets = {target for _, target in pairs}
    try:
        for source, target in pairs:
            temporary = source.with_name(f".__hos_rename_tmp_{uuid4().hex}")
            while temporary in targets or _exists(temporary):
                temporary = source.with_name(f".__hos_rename_tmp_{uuid4().hex}")
            _move(source, temporary)
            staged.append((source, temporary, target))
        for source, temporary, target in staged:
            _move(temporary, target)
            finalized.append((source, temporary, target))
    except OSError as error:
        errors = [str(error)]
        remaining = staged[len(finalized):]
        # Clear final names before restoring originals. A final name can also
        # be another file's original name, as in a swap or a rename chain.
        unrecovered = []
        for source, temporary, target in reversed(finalized):
            try:
                _move(target, temporary)
                remaining.append((source, temporary, target))
            except OSError as restore_error:
                unrecovered.append((source, target))
                errors.append(f"Could not restore {source} from {target}: {restore_error}")
        for source, temporary, _ in remaining:
            try:
                _move(temporary, source)
            except OSError as restore_error:
                unrecovered.append((source, temporary))
                errors.append(f"Could not restore {source} from {temporary}: {restore_error}")
        if not unrecovered:
            errors.append("All original file names were restored.")
        return unrecovered, errors
    return pairs, []


class _RenamerDialog(QtWidgets.QDialog if QtWidgets else object):
    def __init__(self, folder):
        super().__init__(hou.qt.mainWindow())
        self.folder = folder
        self.pairs = []
        self.setWindowTitle(_TITLE)
        self.setMinimumSize(780, 560)
        self._build_ui()
        self._refresh_preview()

    def _build_ui(self):
        layout = QtWidgets.QVBoxLayout(self)

        folder_row = QtWidgets.QHBoxLayout()
        folder_row.addWidget(QtWidgets.QLabel("Folder:"))
        folder_label = QtWidgets.QLabel(str(self.folder))
        folder_label.setTextInteractionFlags(QtCore.Qt.TextInteractionFlag.TextSelectableByMouse)
        folder_row.addWidget(folder_label, 1)
        layout.addLayout(folder_row)

        controls = QtWidgets.QGridLayout()
        self.recursive = QtWidgets.QCheckBox("Include subfolders")
        self.recursive.stateChanged.connect(self._refresh_preview)
        self.filter_edit = QtWidgets.QLineEdit("*")
        self.filter_edit.setToolTip("Comma-separated patterns, for example *.exr, *.rat")
        self.filter_edit.editingFinished.connect(self._refresh_preview)
        self.numbered_only = QtWidgets.QCheckBox("Only files with numeric suffixes")
        self.numbered_only.setChecked(True)
        self.numbered_only.stateChanged.connect(self._refresh_preview)
        self.prefix_edit = QtWidgets.QLineEdit()
        self.prefix_edit.setPlaceholderText("Optional prefix")
        self.suffix_edit = QtWidgets.QLineEdit()
        self.suffix_edit.setPlaceholderText("Optional suffix before extension")
        self.find_edit = QtWidgets.QLineEdit()
        self.find_edit.setPlaceholderText("Text to replace")
        self.replace_edit = QtWidgets.QLineEdit()
        self.replace_edit.setPlaceholderText("Replacement text")
        self.number_mode = QtWidgets.QComboBox()
        self.number_mode.addItems(("Renumber sequentially", "Preserve existing numbers"))
        self.number_mode.currentTextChanged.connect(self._refresh_preview)
        self.number_position = QtWidgets.QComboBox()
        self.number_position.addItems(("Keep original position", "Move number to beginning", "Move number to end"))
        self.number_position.currentTextChanged.connect(self._refresh_preview)
        self.start_spin = QtWidgets.QSpinBox()
        self.start_spin.setRange(-999999, 999999)
        self.start_spin.setValue(1)
        self.padding_spin = QtWidgets.QSpinBox()
        self.padding_spin.setRange(1, 12)
        self.padding_spin.setValue(2)
        self.increment_spin = QtWidgets.QSpinBox()
        self.increment_spin.setRange(1, 999999)
        self.increment_spin.setValue(1)

        controls.addWidget(QtWidgets.QLabel("File filter:"), 0, 0)
        controls.addWidget(self.filter_edit, 0, 1)
        controls.addWidget(self.recursive, 0, 2)
        controls.addWidget(self.numbered_only, 0, 3)
        controls.addWidget(QtWidgets.QLabel("Prefix:"), 1, 0)
        controls.addWidget(self.prefix_edit, 1, 1)
        controls.addWidget(QtWidgets.QLabel("Suffix:"), 1, 2)
        controls.addWidget(self.suffix_edit, 1, 3)
        controls.addWidget(QtWidgets.QLabel("Find text:"), 2, 0)
        controls.addWidget(self.find_edit, 2, 1)
        controls.addWidget(QtWidgets.QLabel("Replace with:"), 2, 2)
        controls.addWidget(self.replace_edit, 2, 3)
        controls.addWidget(QtWidgets.QLabel("Number handling:"), 3, 0)
        controls.addWidget(self.number_mode, 3, 1)
        controls.addWidget(QtWidgets.QLabel("Number position:"), 3, 2)
        controls.addWidget(self.number_position, 3, 3)
        controls.addWidget(QtWidgets.QLabel("Start:"), 4, 0)
        controls.addWidget(self.start_spin, 4, 1)
        controls.addWidget(QtWidgets.QLabel("Padding:"), 4, 2)
        controls.addWidget(self.padding_spin, 4, 3)
        controls.addWidget(QtWidgets.QLabel("Increment:"), 5, 0)
        controls.addWidget(self.increment_spin, 5, 1)
        layout.addLayout(controls)

        for widget in (
            self.prefix_edit,
            self.suffix_edit,
            self.find_edit,
            self.replace_edit,
            self.start_spin,
            self.padding_spin,
            self.increment_spin,
        ):
            if hasattr(widget, "textChanged"):
                widget.textChanged.connect(self._refresh_preview)
            else:
                widget.valueChanged.connect(self._refresh_preview)

        self.summary = QtWidgets.QLabel()
        layout.addWidget(self.summary)
        self.table = QtWidgets.QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(("Current name", "New name", "Status"))
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QtWidgets.QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table, 1)

        buttons = QtWidgets.QDialogButtonBox()
        self.refresh_button = buttons.addButton("Refresh Preview", QtWidgets.QDialogButtonBox.ButtonRole.ActionRole)
        self.rename_button = buttons.addButton("Rename Files", QtWidgets.QDialogButtonBox.ButtonRole.AcceptRole)
        self.cancel_button = buttons.addButton("Cancel", QtWidgets.QDialogButtonBox.ButtonRole.RejectRole)
        self.refresh_button.clicked.connect(self._refresh_preview)
        self.rename_button.clicked.connect(self._confirm_rename)
        self.cancel_button.clicked.connect(self.reject)
        layout.addWidget(buttons)

    def _refresh_preview(self, *_args):
        try:
            files = _find_files(self.folder, self.recursive.isChecked(), self.filter_edit.text())
        except OSError as error:
            self.summary.setText(f"Scan error: {error}")
            self.table.setRowCount(0)
            self.rename_button.setEnabled(False)
            return
        self.pairs, skipped = _build_pairs(
            files,
            self.start_spin.value(),
            self.padding_spin.value(),
            self.increment_spin.value(),
            self.prefix_edit.text(),
            self.suffix_edit.text(),
            self.find_edit.text(),
            self.replace_edit.text(),
            self.number_mode.currentText(),
            self.number_position.currentText(),
            self.numbered_only.isChecked(),
        )
        self.table.setRowCount(len(files))
        pair_lookup = {source: target for source, target in self.pairs}
        for row, path in enumerate(files):
            target = pair_lookup.get(path)
            current = str(path.relative_to(self.folder))
            new_name = str(target.relative_to(self.folder)) if target else current
            status = "Ready" if target else "Unchanged"
            for column, value in enumerate((current, new_name, status)):
                self.table.setItem(row, column, QtWidgets.QTableWidgetItem(value))
        self.summary.setText(f"Found {len(files)} file(s); {len(self.pairs)} ready to rename; {skipped} skipped.")
        self.rename_button.setEnabled(bool(self.pairs))

    def _confirm_rename(self):
        errors = _validate_pairs(self.pairs)
        if errors:
            QtWidgets.QMessageBox.warning(self, _TITLE, "\n\n".join(errors))
            return
        message_box = QtWidgets.QMessageBox(self)
        message_box.setWindowTitle(_TITLE)
        message_box.setText(f"Rename {len(self.pairs)} file(s)?\n\nThis cannot be undone automatically.")
        yes_button = message_box.addButton("Yes", QtWidgets.QMessageBox.ButtonRole.AcceptRole)
        no_button = message_box.addButton("No", QtWidgets.QMessageBox.ButtonRole.RejectRole)
        message_box.setDefaultButton(no_button)
        message_box.exec()
        if message_box.clickedButton() is not yes_button:
            return
        renamed, errors = _rename_pairs(self.pairs)
        if errors:
            QtWidgets.QMessageBox.critical(self, _TITLE, "\n\n".join(errors))
        else:
            QtWidgets.QMessageBox.information(self, _TITLE, f"Renamed {len(renamed)} file(s).")
        self._refresh_preview()


def run():
    """Open the HOS File Renamer dialog."""
    if QtWidgets is None:
        hou.ui.displayMessage(
            "The HOS File Renamer requires Houdini's PySide6 support.",
            title=_TITLE,
            severity=hou.severityType.Error,
        )
        return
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
    dialog = _RenamerDialog(folder)
    dialog.exec()
