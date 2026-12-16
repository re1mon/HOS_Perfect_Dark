"""Select installed Perfect Dark components and restore their prior settings."""

from collections.abc import Callable
from dataclasses import dataclass
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

import hou

try:
    from PySide6 import QtCore, QtWidgets
except ImportError:
    QtCore = QtWidgets = None


_TITLE = "HOS Perfect Dark Setup"
_ROOT = Path(__file__).resolve().parents[1]
_SHELF_SET = "HOS_PerfectDark_Utilities_Set"


@dataclass(frozen=True)
class _Component:
    label: str
    resource: str
    target: str | bool
    read: Callable
    write: Callable


def _desktop(name):
    desktop = hou.ui.desktop(name)
    if desktop is None:
        raise ValueError(f"Desktop is unavailable: {name}")
    return desktop


def _shelf_active(desktop_name):
    return any(shelf.name() == _SHELF_SET for shelf in _desktop(desktop_name).shelfDock().shelfSets())


def _set_shelf(active, desktop_name):
    if not re.fullmatch(r"[\w .-]+", desktop_name):
        raise ValueError(f"Unsupported desktop name: {desktop_name}")
    if active and _SHELF_SET not in hou.shelves.shelfSets():
        raise ValueError("The Perfect Dark shelf set is unavailable.")
    action = "add" if active else "remove"
    _, error = hou.hscript(f'shelfdock -d "{desktop_name}" {action} {_SHELF_SET}')
    if error.strip():
        raise RuntimeError(error.strip())


def _components():
    # Houdini 22's own theme and syntax editors use these modules. HOM exposes
    # a theme setter, but the live theme ID and syntax repaint use these helpers.
    from hutil.qt.pluto import themes
    from hutil.qt.prefs import hcs, syntax

    def theme_id():
        return themes.globalThemeManager().appThemeID

    def set_theme(name):
        hou.ui.setApplicationTheme(name)

    def syntax_id():
        return hou.getPreference(syntax.SCHEME_PREF) or syntax.DEFAULT_ID

    def set_syntax(name):
        if not any(preset.id == name for preset in syntax.syntaxPresets()):
            raise ValueError(f"Syntax color scheme is unavailable: {name}")
        if not hou.setPreference(syntax.SCHEME_PREF, name):
            raise RuntimeError("Houdini could not set the syntax color preference.")
        hou.savePreferences("pluto_ui")
        hcs.overrideSyntaxColors(QtWidgets.QApplication.instance(), themes.appTheme())

    keymap = "hotkeys/re1mon_perfectdark_shortcuts.keymap2"

    def set_keymap(name):
        path = str(_ROOT / keymap) if name == Path(keymap).stem else None
        if not hou.hotkeys.loadKeymap(name, path):
            raise ValueError(f"Houdini could not load keymap: {name}")

    try:
        theme_id_target = themes.globalThemeManager().metadataForID("re1mon_PerfectDark").uniqueID
    except themes.ThemeNotFound:
        theme_id_target = "re1mon_PerfectDark"
    return {
        "theme": _Component("UI theme", "config/Themes/re1mon_perfectdark.theme.json",
                            theme_id_target, theme_id, set_theme),
        "syntax": _Component("Syntax colors", "config/ColorSchemes/re1mon_syntax_colors.json",
                             "re1mon_syntax_colors", syntax_id, set_syntax),
        "keymap": _Component("Keyboard shortcuts", keymap, Path(keymap).stem,
                             hou.hotkeys.currentKeymap, set_keymap),
        "desktop": _Component("Desktop layout", "desktop/Perfect_Dark.desk", "Perfect_Dark",
                              lambda: hou.ui.curDesktop().name(),
                              lambda name: _desktop(name).setAsCurrent()),
        "shelf": _Component("Utilities shelf", "toolbar/HOS_PerfectDark_Utilities.shelf",
                            True, _shelf_active, _set_shelf),
    }


class _Setup:
    def __init__(self, path, components):
        self.path = path
        self.components = components

    def load(self):
        try:
            with self.path.open(encoding="utf-8") as file:
                data = json.load(file)
        except FileNotFoundError:
            return {}
        if not isinstance(data, dict) or data.get("version") != 1:
            raise ValueError("Unrecognized Perfect Dark restore file.")
        entries = data.get("components")
        if not isinstance(entries, dict):
            raise ValueError("Invalid Perfect Dark restore file.")
        for key, entry in entries.items():
            value_type = bool if key == "shelf" else str
            if (key not in self.components or not isinstance(entry, dict)
                    or type(entry.get("previous")) is not value_type
                    or type(entry.get("applied")) is not value_type
                    or (key == "shelf" and not isinstance(entry.get("desktop"), str))):
                raise ValueError(f"Invalid restore entry for {key}.")
        return entries

    def _save(self, entries):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.path.parent,
                                delete=False) as file:
            temporary = Path(file.name)
        try:
            temporary.write_text(json.dumps({"version": 1, "components": entries}, indent=2) + "\n",
                                 encoding="utf-8")
            temporary.replace(self.path)
        finally:
            temporary.unlink(missing_ok=True)

    def apply(self, selected):
        entries = self.load()
        messages = []
        for key, component in self.components.items():
            if key not in selected:
                continue
            if not (_ROOT / component.resource).is_file():
                messages.append(f"{component.label}: package resource is missing.")
                continue
            if key == "shelf" and "desktop" in selected and hou.ui.curDesktop().name() != "Perfect_Dark":
                messages.append("Utilities shelf: desktop switch failed. Shelf changes were skipped.")
                continue
            context = {"desktop": hou.ui.curDesktop().name()} if key == "shelf" else {}
            try:
                current = component.read(*context.values())
                if current == component.target:
                    continue
                if key != "shelf" and not current:
                    raise ValueError("The current setting has no restorable name.")
                previous_entry = entries.get(key)
                if previous_entry and key == "shelf" and previous_entry["desktop"] != context["desktop"]:
                    raise ValueError("Revert the previous shelf change before adding it on another desktop.")
                entry = {"previous": current, "applied": component.target, **context}
                self._save({**entries, key: entry})
                entries[key] = entry
                component.write(component.target, *context.values())
                if component.read(*context.values()) != component.target:
                    raise RuntimeError("Houdini did not activate this component.")
            except (hou.Error, OSError, RuntimeError, ValueError) as error:
                messages.append(f"{component.label}: {error}")
        return messages

    def revert(self):
        entries = self.load()
        messages = []
        # Restore the shelf on the desktop it belongs to before switching back.
        for key in reversed(self.components):
            if key not in entries:
                continue
            component = self.components[key]
            entry = entries[key]
            context = (entry["desktop"],) if key == "shelf" else ()
            try:
                current = component.read(*context)
                if current == entry["applied"]:
                    component.write(entry["previous"], *context)
                    if component.read(*context) != entry["previous"]:
                        raise RuntimeError("Houdini did not restore the previous setting.")
                elif current != entry["previous"]:
                    messages.append(f"{component.label}: kept the setting you selected after Apply.")
                remaining = {name: saved for name, saved in entries.items() if name != key}
                self._save(remaining)
                entries = remaining
            except (hou.Error, OSError, RuntimeError, ValueError) as error:
                messages.append(f"{component.label}: {error}")
        return messages


class _SetupDialog(QtWidgets.QDialog if QtWidgets else object):
    def __init__(self, setup):
        super().__init__(hou.qt.mainWindow())
        self.setup = setup
        self.setWindowTitle(_TITLE)
        self.setMinimumWidth(430)
        self.rows = {}

        layout = QtWidgets.QVBoxLayout(self)
        intro = QtWidgets.QLabel(
            "Select the installed components to use. Revert restores settings changed here."
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        grid = QtWidgets.QGridLayout()
        grid.setColumnStretch(0, 1)
        for row, (key, component) in enumerate(setup.components.items()):
            checkbox = QtWidgets.QCheckBox(component.label)
            checkbox.toggled.connect(self._selection_changed)
            status = QtWidgets.QLabel()
            grid.addWidget(checkbox, row, 0)
            grid.addWidget(status, row, 1)
            self.rows[key] = (checkbox, status)
        layout.addLayout(grid)

        buttons = QtWidgets.QDialogButtonBox()
        self.apply_button = buttons.addButton("Apply", QtWidgets.QDialogButtonBox.ButtonRole.ActionRole)
        self.revert_button = buttons.addButton("Revert", QtWidgets.QDialogButtonBox.ButtonRole.ActionRole)
        refresh = buttons.addButton("Refresh", QtWidgets.QDialogButtonBox.ButtonRole.ActionRole)
        buttons.addButton(QtWidgets.QDialogButtonBox.StandardButton.Close)
        self.apply_button.clicked.connect(self._apply)
        self.revert_button.clicked.connect(self._revert)
        refresh.clicked.connect(self._refresh)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self._refresh()

    def _selection_changed(self):
        self.apply_button.setEnabled(self.readable and any(
            checkbox.isEnabled() and checkbox.isChecked() for checkbox, _ in self.rows.values()
        ))

    def _refresh(self):
        try:
            entries = self.setup.load()
            self.readable = True
        except (OSError, ValueError) as error:
            entries = {}
            self.readable = False
            QtWidgets.QMessageBox.warning(self, _TITLE, str(error))
        for key, (checkbox, status) in self.rows.items():
            component = self.setup.components[key]
            available = (_ROOT / component.resource).is_file()
            checkbox.setEnabled(available)
            if not available:
                checkbox.setChecked(False)
            if key in entries:
                status.setText("Restore point saved")
            else:
                status.setText("Available" if available else "Missing")
        self.revert_button.setEnabled(bool(entries) and self.readable)
        self._selection_changed()

    def _perform(self, action):
        try:
            self.setup.path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            QtWidgets.QMessageBox.warning(self, _TITLE, str(error))
            return
        lock = QtCore.QLockFile(str(self.setup.path.with_suffix(".lock")))
        if not lock.tryLock(0):
            QtWidgets.QMessageBox.warning(self, _TITLE, "Setup is busy or its preference folder is unavailable.")
            return
        try:
            messages = action()
        except (OSError, ValueError) as error:
            messages = [str(error)]
        finally:
            lock.unlock()
        if messages:
            QtWidgets.QMessageBox.warning(self, _TITLE, "\n\n".join(messages))
        self._refresh()

    def _apply(self):
        selected = {key for key, (checkbox, _) in self.rows.items()
                    if checkbox.isEnabled() and checkbox.isChecked()}
        self._perform(lambda: self.setup.apply(selected))

    def _revert(self):
        self._perform(self.setup.revert)


def run():
    """Open the Perfect Dark setup dialog from the utilities shelf."""
    if not hou.isUIAvailable():
        raise RuntimeError("Perfect Dark Setup requires the Houdini interface.")
    try:
        if QtWidgets is None:
            raise ImportError("Perfect Dark Setup requires PySide6.")
        components = _components()
    except (ImportError, AttributeError, LookupError, ValueError, RuntimeError, hou.Error) as error:
        hou.ui.displayMessage(str(error), title=_TITLE, severity=hou.severityType.Error)
        return
    path = Path(hou.homeHoudiniDirectory()) / "PerfectDark" / "setup_state.json"
    _SetupDialog(_Setup(path, components)).exec()
