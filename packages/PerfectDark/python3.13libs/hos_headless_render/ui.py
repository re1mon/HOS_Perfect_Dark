"""Non-modal shelf dialog. Only the main Qt thread calls interactive HOM."""
from pathlib import Path
import os
import hou
from PySide6 import QtCore, QtWidgets as W
from . import inspection, launcher, preferences, validation
from .job import read_json, stamp
from .adapters import describe


def button(label, slot):
    widget = W.QPushButton(label)
    widget.setAutoDefault(False)
    widget.clicked.connect(slot)
    return widget


def row(*items):
    layout = W.QHBoxLayout()
    for item in items:
        layout.addWidget(item)
    return layout


class FrameField(W.QDoubleSpinBox):
    def textFromValue(self, value):
        return f"{value:.3f}".rstrip("0").rstrip(".").replace(".", self.locale().decimalPoint())


class Dialog(W.QDialog):
    def __init__(self):
        super().__init__(hou.qt.mainWindow() if hou.isUIAvailable() else None)
        self.setWindowTitle("HOS Headless Render")
        self.resize(620, 640)
        self.data = {}
        self.process = None
        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.poll)
        outer = W.QVBoxLayout(self)
        self.panel = W.QWidget()
        outer.addWidget(self.panel)
        layout = W.QVBoxLayout(self.panel)
        layout.setContentsMargins(0, 0, 0, 0)

        def section(title):
            box = W.QGroupBox(title)
            layout.addWidget(box)
            form = W.QFormLayout(box)
            form.setFieldGrowthPolicy(W.QFormLayout.AllNonFixedFieldsGrow)
            return form

        scene = section("Scene")
        self.hip = W.QLineEdit()
        self.hip.setReadOnly(True)
        scene.addRow(row(self.hip, button("Browse…", self.browse),
                         button("Current", self.current), button("Refresh", self.refresh)))
        render = section("Renderer")
        self.renderer = W.QLabel("—")
        self.node = W.QComboBox()
        render.addRow("Render node", self.node)
        render.addRow("Detected renderer", self.renderer)
        self.node.currentIndexChanged.connect(self.details)

        frame = section("Frame Range")
        self.original = W.QLabel()
        frame.addRow("Original", self.original)
        self.frames = W.QCheckBox("Override")
        self.fields = []
        controls = row(self.frames)
        for label in ("Start", "End", "Step"):
            field = FrameField()
            field.setDecimals(3)
            field.setRange(0.001 if label == "Step" else -10000000, 10000000)
            controls.addWidget(W.QLabel(label))
            controls.addWidget(field, 1)
            field.setEnabled(False)
            self.frames.toggled.connect(field.setEnabled)
            self.fields.append(field)
        frame.addRow(controls)

        out = section("Output")
        self.picture = W.QLineEdit()
        self.picture.setReadOnly(True)
        out.addRow("Original", self.picture)
        self.override = W.QCheckBox("Override")
        self.output = W.QLineEdit()
        self.output.setPlaceholderText("$HIP/render/beauty.$F4.exr")
        browse = button("Browse…", self.output_path)
        for widget in (self.output, browse):
            widget.setEnabled(False)
            self.override.toggled.connect(widget.setEnabled)
        out.addRow(row(self.override, self.output, browse))

        execution = section("Execution")
        prefs = preferences.load()
        self.options = {}
        for key, label in (("save", "Save current HIP before launch"),
                           ("ignore", "Continue on scene load warnings"),
                           ("console", "Show render console"), ("log", "Generate render log"),
                           ("close", "Close Houdini after first frame"),
                           ("remember", "Remember preferences")):
            check = W.QCheckBox(label)
            check.setChecked(key != "close" and bool(prefs.get(key, True)))
            self.options[key] = check
        for left, right in (("save","ignore"), ("console","log"), ("close","remember")):
            execution.addRow(self.options[left], self.options[right])
        layout.addLayout(row(button("Validate Job", lambda: self.submit("validate")),
                             button("Copy Command", lambda: self.submit("copy")),
                             button("Launch Render", lambda: self.submit("launch"))))
        self.status = W.QPlainTextEdit()
        self.status.setReadOnly(True)
        self.status.setMaximumHeight(105)
        outer.addWidget(self.status)
        self.say = self.status.setPlainText

    def closeEvent(self, event):
        self.options["close"].setChecked(False)
        super().closeEvent(event)

    def current(self):
        if self.process:
            return
        self.local = True
        self.hip.setText(hou.hipFile.path())
        self.refresh()

    def browse(self):
        path, _ = W.QFileDialog.getOpenFileName(self, "Inspect a trusted Houdini scene",
                                                self.hip.text(), "Houdini (*.hip *.hiplc *.hipnc)")
        if path:
            self.local = os.path.normcase(path) == os.path.normcase(hou.hipFile.path())
            self.hip.setText(path)
            self.refresh()

    def output_path(self):
        path, _ = W.QFileDialog.getSaveFileName(self, "Output image sequence",
                                                 self.output.text(), "Images (*.*)")
        if path:
            self.output.setText(Path(path).as_posix())

    def base(self):
        hip = self.hip.text()
        return dict(hip=hip, stamp=stamp(hip), **{k: w.isChecked() for k,w in self.options.items()})

    def refresh(self):
        self.options["save"].setEnabled(self.local)
        self.options["close"].setChecked(False)
        self.node.clear()
        self.data = {}
        try:
            if self.local:
                self.hip.setText(hou.hipFile.path())
                self.loaded(inspection.inspect_scene())
            else:
                self.start(dict(self.base(), action="inspect"))
        except Exception as exc:
            self.say(str(exc))

    def loaded(self, data):
        self.data = data
        for info in data["nodes"]:
            self.node.addItem(info["path"], info)
        self.say("\n".join([f"{len(data['nodes'])} compatible render node(s) found.",
                            *data["warnings"]]))

    def details(self):
        info = self.node.currentData() or {}
        self.renderer.setText(info.get("renderer", "—"))
        self.frames.setChecked(False)
        self.override.setChecked(False)
        self.override.setEnabled(bool(info.get("safe")))
        self.override.setToolTip("" if info.get("safe") else "Requires a single render product")
        self.picture.setText(info.get("output") or "")
        self.output.clear()
        values = info.get("frames")
        if not values:
            summary = "Stage range" if info else ""
        elif info["mode"] == "off":
            summary = f"Current frame ({values[0]:g})"
        else:
            summary = f"Start {values[0]:g}     End {values[1]:g}     Step {values[2]:g}"
        self.original.setText(summary)
        for field, value in zip(self.fields, values or [1,1,1]):
            field.setValue(value)

    def submit(self, action):
        try:
            info = self.node.currentData()
            if not info:
                raise ValueError("Select a compatible render node.")
            launcher.executable()
            if self.local:
                if hou.hipFile.path() != self.hip.text():
                    raise ValueError("Current scene changed. Click Current.")
                live = describe(hou.node(info["path"]))
                if not live or live["renderer"] != info["renderer"] or live["output"] != info["output"]:
                    raise ValueError("Node or output changed. Refresh first.")
                info = live
                if hou.hipFile.isNewFile():
                    raise ValueError("Save the scene with Save As, then click Current.")
                if hou.hipFile.hasUnsavedChanges():
                    if action != "launch" or not self.options["save"].isChecked():
                        raise ValueError("Save changes first or enable Save and launch.")
                    if hou.ui.displayMessage("Save changes to the current HIP?",
                                             buttons=("Save", "Cancel"), default_choice=0,
                                             close_choice=1, title="Save HIP") != 0:
                        return
                    hou.hipFile.save()
                    if hou.hipFile.hasUnsavedChanges():
                        raise ValueError("Scene still has unsaved changes.")
            job = dict(self.base(), action="render", node=info["path"], renderer=info["renderer"],
                       safe=info["safe"], frame=hou.frame() if self.local else self.data["frame"],
                       frames=[f.value() for f in self.fields] if self.frames.isChecked() else None,
                       output=self.output.text().strip() if self.override.isChecked() else None)
            if not self.local and job["stamp"] != self.inspected:
                raise ValueError("External HIP changed. Refresh first.")
            validation.validate(job)
            if job["output"] and not job["frames"] and info["frames"]:
                validation.validate(dict(job, frames=info["frames"]))
            if action == "validate":
                self.say("Scene, selected node and job settings checked. Worker rechecks on load.")
                return
            preferences.save({k: job[k] for k in self.options if k != "close"})
            if action == "copy":
                W.QApplication.clipboard().setText(launcher.command(job))
                self.say("PowerShell command copied. Keep the .hos_render job folder until execution.")
                return
            if job["close"] and hou.hipFile.hasUnsavedChanges():
                raise ValueError("Save the open scene before enabling auto-close.")
            self.start(job)
        except Exception as exc:
            self.say(str(exc))

    def start(self, job):
        self.task = job
        self.gui_scene = hou.hipFile.path()
        self.process, self.directory = launcher.launch(job)
        self.panel.setEnabled(False)
        self.say(f"Starting Hython…\n{self.directory}")
        self.timer.start(500)

    def poll(self):
        code = self.process.poll()
        try:
            result = read_json(self.directory / "status.json")
        except (OSError, ValueError):
            result = {}
        state = result.get("state")
        message = result.get("message", "Waiting for Hython…")
        self.say(f"{message}\n{self.directory}")
        if code is not None:
            self.timer.stop()
            self.process = None
            self.panel.setEnabled(True)
            if code or state != "done":
                self.options["close"].setChecked(False)
                self.say(f"Worker failed ({code}). Check startup.log in {self.directory}\n{message}")
                return
            if self.task["action"] == "inspect":
                self.inspected = self.task["stamp"]
                self.loaded(result)
                return
        if ((state == "frame_complete" or (state == "done" and result.get("verified")))
                and self.task["action"] == "render"
                and self.options["close"].isChecked()):
            self.options["close"].setChecked(False)
            self.timer.stop()
            QtCore.QTimer.singleShot(0, self.request_close)

    def request_close(self):
        if (self.isVisible() and hou.hipFile.path() == self.gui_scene
                and not hou.hipFile.hasUnsavedChanges()
                and (not self.process or self.process.poll() in (None, 0))):
            if hou.qt.mainWindow().close():
                return
        if self.process:
            self.timer.start(500)
