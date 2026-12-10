"""HOS three-line alignment viewer state for Houdini 22."""

from __future__ import annotations

import hou

import hos_three_point_aligner as align_math


START_TARGET_OBJ_PATH = None


def _safe_remove_event_callback(callback):
    try:
        hou.ui.removeEventLoopCallback(callback)
    except Exception:
        pass


STATE_NAME = "hos_three_point_line_aligner_v38"
STATE_LABEL = "HOS Three-Point Line Aligner"


def _frame_matrix(frame):
    origin, x_axis, y_axis, z_axis = frame
    return hou.Matrix4((
        x_axis[0], x_axis[1], x_axis[2], 0.0,
        y_axis[0], y_axis[1], y_axis[2], 0.0,
        z_axis[0], z_axis[1], z_axis[2], 0.0,
        origin[0], origin[1], origin[2], 1.0,
    ))


def _world_point(sop_node, point):
    creator = sop_node.creator()
    if isinstance(creator, hou.ObjNode):
        return point.position() * creator.worldTransform()
    return point.position()


def _selected_point(selection):
    nodes = selection.nodes()
    selections = selection.selections()
    if len(nodes) != 1 or len(selections) != 1:
        raise hou.Error("Select exactly one point on one SOP.")
    sop_node = nodes[0]
    points = selections[0].points(sop_node.geometry())
    if len(points) != 1:
        raise hou.Error("Select exactly one point.")
    point = points[0]
    return sop_node, tuple(point.position()), tuple(_world_point(sop_node, point))


class ThreePointLineState:
    """Pick three points on the object to move and three destination points."""

    def __init__(self, state_name, scene_viewer):
        self.state_name = state_name
        self.scene_viewer = scene_viewer
        self.target_local_points = []
        self.target_world_points = []
        self.reference_world_points = []
        self.target_sop = None
        self.start_target_obj_path = None
        self.destination_obj = None
        self.destination_sop = None
        self.target_frame_override = None
        self._phase = "target"
        self._finish_scheduled = False
        self._selector_restart_scheduled = False
        self._selector_to_start = "target_points"
        self._initial_message_scheduled = False

    def onEnter(self, kwargs):
        self.target_local_points = []
        self.target_world_points = []
        self.reference_world_points = []
        self.target_sop = None
        self.start_target_obj_path = START_TARGET_OBJ_PATH
        self.destination_obj = None
        self.destination_sop = None
        self.target_frame_override = None
        self._phase = "target"
        self._finish_scheduled = False
        self._selector_restart_scheduled = False
        self._selector_to_start = "target_points"
        self._initial_message_scheduled = False
        self._set_instruction("Hold Shift and pick 3 points in order:\n0 = INITIAL  |  1 = FORWARD  |  2 = PLANE")
        self.scene_viewer.setPromptMessage("Hold Shift: 0=INITIAL, 1=FORWARD, 2=PLANE; then press Enter")
        self._initial_message_scheduled = True
        hou.ui.addEventLoopCallback(self._initial_message_callback)

    def onExit(self, kwargs):
        if self._initial_message_scheduled:
            _safe_remove_event_callback(self._initial_message_callback)
            self._initial_message_scheduled = False

    def _set_instruction(self, text):
        self.scene_viewer.setPromptMessage(text.replace("\n", "  —  "))
        self.scene_viewer.curViewport().draw()

    def _initial_message_callback(self):
        _safe_remove_event_callback(self._initial_message_callback)
        self._initial_message_scheduled = False
        self._set_instruction("Hold Shift and pick 3 points in order:\n0 = INITIAL  |  1 = FORWARD  |  2 = PLANE")
        self.scene_viewer.setPromptMessage("Hold Shift: 0=INITIAL, 1=FORWARD, 2=PLANE; then press Enter")

    def onSelection(self, kwargs):
        try:
            selection = kwargs["selection"]
            nodes = selection.nodes()
            selections = selection.selections()
            if len(nodes) != 1 or len(selections) != 1:
                raise hou.Error("Select three points on one SOP.")
            sop_node = nodes[0]
            if self.start_target_obj_path and sop_node.creator().path() != self.start_target_obj_path:
                raise hou.Error("Pick points on the object selected at the start of the tool.")
            points = selections[0].points(sop_node.geometry())
            if len(points) != 3:
                raise hou.Error("Select exactly three points in order, then press Enter.")
        except Exception as exc:
            hou.ui.displayMessage(str(exc), severity=hou.severityType.Error)
            return False

        if self._phase == "target":
            self.target_sop = sop_node
            self.target_local_points = [tuple(point.position()) for point in points]
            self.target_world_points = [tuple(_world_point(sop_node, point)) for point in points]
            self._set_instruction("THREE BASE POINTS CAPTURED\nChoose GROUND or DESTINATION OBJECT")
            choice = hou.ui.displayMessage(
                "Three object points captured. Choose the destination type.",
                buttons=("Pick Destination Object", "Use Ground Plane", "Cancel"),
                severity=hou.severityType.Message,
            )
            if choice == 1:
                self._prepare_ground_destination()
                return True
            if choice == 2:
                self._reset_selection()
                return True
            self._phase = "reference"
            self._set_instruction("OBJECT MODE\nSelect the DESTINATION OBJECT")
            self.scene_viewer.setPromptMessage("Select the destination geometry object")
            self._schedule_destination_object_selection()
            return True

        if self.destination_obj is None or sop_node.creator().path() != self.destination_obj.path():
            hou.ui.displayMessage(
                "Pick destination points on the selected destination object.",
                severity=hou.severityType.Error,
            )
            return False
        self.destination_sop = sop_node
        self.reference_world_points = [tuple(_world_point(sop_node, point)) for point in points]
        self._set_instruction("DESTINATION FRAME COMPLETE\nCreating the aligned copy")
        return True

    def _prepare_ground_destination(self):
        points = self.target_world_points
        source_frame = align_math.build_point_frame(*points)
        origin, _, _, _ = source_frame
        # Ground yaw is defined only by the explicit point-0 -> point-1 line.
        # Do not derive it from the plane normal or from point 2.
        raw_forward = (
            points[1][0] - points[0][0],
            points[1][1] - points[0][1],
            points[1][2] - points[0][2],
        )
        raw_length = (raw_forward[0] ** 2 + raw_forward[1] ** 2 + raw_forward[2] ** 2) ** 0.5
        source_forward = (
            raw_forward[0] / raw_length,
            raw_forward[1] / raw_length,
            raw_forward[2] / raw_length,
        )
        target_creator = self.target_sop.creator()
        if isinstance(target_creator, hou.ObjNode):
            center = self.target_sop.geometry().boundingBox().center() * target_creator.worldTransform()
        else:
            center = self.target_sop.geometry().boundingBox().center()
        # A base plane has two valid normals. Choose the one pointing toward
        # the object so a reversed point winding cannot turn the scan upside
        # down. Keep X/forward unchanged while flipping Y and Z together.
        toward_object = (center[0] - origin[0], center[1] - origin[1], center[2] - origin[2])
        if align_math._dot(toward_object, source_frame[3]) < 0.0:
            source_frame = (source_frame[0], source_frame[1], align_math._mul(source_frame[2], -1.0), align_math._mul(source_frame[3], -1.0))
        self.target_frame_override = source_frame
        # Point 0 -> point 1 is the object's forward axis. The destination
        # frame is canonical: that axis becomes Houdini world +Z.
        length = (source_forward[0] ** 2 + source_forward[1] ** 2 + source_forward[2] ** 2) ** 0.5
        if length <= align_math.EPSILON:
            raise hou.Error("The picked forward direction has zero length.")
        horizontal = (0.0, 0.0, 1.0)
        ground_origin = (0.0, 0.0, 0.0)
        # Destination line 1 defines ground-forward. Destination line 2 is a
        # second point on the ground plane, making the same three-line frame.
        # All three destination points lie on the ground.  The cross-product
        # frame then uses their plane normal as the destination Z axis.  With
        # the ordered three-point frame construction, that normal is the scanned
        # contact-plane normal and is mapped to world +Y by the destination
        # frame.
        side = (1.0, 0.0, 0.0)
        destination = (
            ground_origin,
            (ground_origin[0] + horizontal[0], 0.0, ground_origin[2] + horizontal[2]),
            (ground_origin[0] + side[0], 0.0, ground_origin[2] + side[2]),
        )
        self.reference_world_points = list(destination)
        self._set_instruction("GROUND FRAME READY\nPress Enter to confirm alignment to world Y=0")
        self.scene_viewer.setPromptMessage("Ground frame prepared; press Enter to confirm")

    def _reset_selection(self):
        self.target_local_points = []
        self.target_world_points = []
        self.reference_world_points = []
        self.target_sop = None
        self.target_frame_override = None
        self._phase = "target"
        self._set_instruction("Hold Shift and pick 3 points in order:\n0 = INITIAL  |  1 = FORWARD  |  2 = PLANE")
        self.scene_viewer.setPromptMessage("Hold Shift: 0=INITIAL, 1=FORWARD, 2=PLANE; then press Enter")

    def _schedule_destination_object_selection(self):
        if self._selector_restart_scheduled:
            return
        self._selector_restart_scheduled = True
        hou.ui.addEventLoopCallback(self._destination_object_callback)

    def _destination_object_callback(self):
        _safe_remove_event_callback(self._destination_object_callback)
        self._selector_restart_scheduled = False
        try:
            nodes = self.scene_viewer.selectObjects(
                prompt="Select the destination geometry object",
                quick_select=False,
                use_existing_selection=False,
                allow_multisel=False,
                allowed_types=("geo",),
                label="Destination Object",
            )
            if len(nodes) != 1:
                raise hou.Error("Select exactly one destination geometry object.")
            self.destination_obj = nodes[0]
            self._set_instruction("DESTINATION OBJECT\nHold Shift and pick 3 points in order:\n0 = INITIAL  |  1 = FORWARD  |  2 = PLANE")
            self.scene_viewer.setPromptMessage("Destination: Hold Shift, 0=INITIAL, 1=FORWARD, 2=PLANE; then press Enter")
            selection = self.scene_viewer.selectGeometry(
                prompt="Destination: Shift-select 0=INITIAL, 1=FORWARD, 2=PLANE; press Enter",
                quick_select=False,
                use_existing_selection=False,
                ordered=True,
                geometry_types=[hou.geometryType.Points],
                allow_obj_sel=False,
                allow_other_sops=True,
                consume_selections=True,
            )
            selection_nodes = selection.nodes()
            selection_sets = selection.selections()
            if len(selection_nodes) != 1 or len(selection_sets) != 1:
                raise hou.Error("Select three destination points on one SOP.")
            sop_node = selection_nodes[0]
            if sop_node.creator().path() != self.destination_obj.path():
                raise hou.Error("The destination points must come from the selected destination object.")
            self.destination_sop = sop_node
            points = selection_sets[0].points(sop_node.geometry())
            if len(points) != 3:
                raise hou.Error("Select exactly three destination points, then press Enter.")
            self.reference_world_points = [
                tuple(_world_point(sop_node, point)) for point in points
            ]
            self._finish_callback()
        except hou.OperationInterrupted:
            self._set_instruction("OBJECT MODE CANCELLED\nRun the tool again to restart")
        except Exception as exc:
            hou.ui.displayMessage(str(exc), severity=hou.severityType.Error)

    def onStopSelection(self, kwargs):
        if len(self.target_world_points) != 3 or len(self.reference_world_points) != 3:
            return
        if self._finish_scheduled:
            return
        self._finish_scheduled = True
        hou.ui.addEventLoopCallback(self._finish_callback)

    def _finish_callback(self):
        _safe_remove_event_callback(self._finish_callback)
        try:
            target_frame = self.target_frame_override or align_math.build_point_frame(*self.target_world_points)
            if self.target_frame_override is None:
                target_frame = self._orient_frame_to_object(target_frame, self.target_sop)
            reference_frame = align_math.build_point_frame(*self.reference_world_points)
            if self.destination_sop is not None:
                reference_frame = self._orient_frame_to_object(reference_frame, self.destination_sop)
                reference_frame = self._orient_frame_to_world_up(reference_frame)
                if align_math._dot(target_frame[3], reference_frame[3]) < 0.0:
                    target_frame = (
                        target_frame[0],
                        target_frame[1],
                        align_math._mul(target_frame[2], -1.0),
                        align_math._mul(target_frame[3], -1.0),
                    )
            if self.destination_sop is not None:
                # Object mode uses the centroid of the three picked points as
                # the center of the virtual reference plane. Ground mode keeps
                # its separate world-origin anchor.
                target_origin = tuple(
                    sum(point[index] for point in self.target_world_points) / 3.0
                    for index in range(3)
                )
                reference_origin = tuple(
                    sum(point[index] for point in self.reference_world_points) / 3.0
                    for index in range(3)
                )
                target_frame = (target_origin,) + target_frame[1:]
                reference_frame = (reference_origin,) + reference_frame[1:]

            self._create_result(target_frame, reference_frame)
        except Exception as exc:
            hou.ui.displayMessage(
                "Three-point alignment failed:\n{}".format(exc),
                severity=hou.severityType.Error,
            )

    def _create_result(self, target_frame, reference_frame):
        target_creator = self.target_sop.creator()
        target_world = (
            target_creator.worldTransform()
            if isinstance(target_creator, hou.ObjNode)
            else hou.hmath.identityTransform()
        )
        # Build the world-space mapping first, then convert it back into the
        # selected object's local SOP space because the nodes are inserted in
        # that original geometry container.
        world_transform = target_world * _frame_matrix(target_frame).inverted() * _frame_matrix(reference_frame)
        # Enforce the chosen anchor numerically after the frame solve. Ground
        # mode anchors point 0 at world origin; object mode anchors the virtual
        # plane centroid to the destination plane centroid.
        if self.destination_sop is None:
            anchor_local = self.target_local_points[0]
        else:
            anchor_local = tuple(
                sum(point[index] for point in self.target_local_points) / 3.0
                for index in range(3)
            )
        mapped = hou.Vector3(anchor_local) * world_transform
        desired = hou.Vector3(reference_frame[0])
        delta = desired - mapped
        world_transform = world_transform * hou.hmath.buildTranslate(delta)
        transform = world_transform * target_world.inverted()

        result_obj = target_creator
        alignment = result_obj.createNode("xform", "HOS_3Point_alignment")
        alignment.setInput(0, self.target_sop)
        self._set_transform_sop(alignment, transform)
        alignment.setDisplayFlag(False)
        adjustment = result_obj.createNode("xform", "adjustment")
        adjustment.setInput(0, alignment)
        self._set_transform_sop(adjustment, hou.hmath.identityTransform())
        adjustment.setDisplayFlag(True)
        adjustment.setRenderFlag(True)
        result_obj.layoutChildren()
        result_obj.setDisplayFlag(True)
        result_obj.setSelected(True, clear_all_selected=True)
        self.scene_viewer.setPwd(result_obj)
        self.scene_viewer.setCurrentNode(adjustment, pick_node=True)
        if isinstance(target_creator, hou.ObjNode):
            target_creator.setDisplayFlag(False)

        self.scene_viewer.setPromptMessage(
            "Created aligned copy. Use the adjustment Transform SOP to fine-tune it."
        )
    @staticmethod
    def _orient_frame_to_world_up(frame):
        origin, x_axis, y_axis, z_axis = frame
        if z_axis[1] < 0.0:
            return origin, x_axis, align_math._mul(y_axis, -1.0), align_math._mul(z_axis, -1.0)
        return frame

    @staticmethod
    def _orient_frame_to_object(frame, sop_node):
        origin, x_axis, y_axis, z_axis = frame
        creator = sop_node.creator()
        center = sop_node.geometry().boundingBox().center()
        if isinstance(creator, hou.ObjNode):
            center = center * creator.worldTransform()
        toward_object = (center[0] - origin[0], center[1] - origin[1], center[2] - origin[2])
        if align_math._dot(toward_object, z_axis) < 0.0:
            return origin, x_axis, align_math._mul(y_axis, -1.0), align_math._mul(z_axis, -1.0)
        return frame

    @staticmethod
    def _set_transform_sop(node, matrix):
        values = matrix.explode()
        node.parm("xOrd").set("srt")
        node.parm("rOrd").set("xyz")
        for name, value in zip(("tx", "ty", "tz"), values["translate"]):
            node.parm(name).set(value)
        for name, value in zip(("rx", "ry", "rz"), values["rotate"]):
            node.parm(name).set(value)
        for name, value in zip(("sx", "sy", "sz"), values["scale"]):
            node.parm(name).set(value)
        for name, value in zip(("shear1", "shear2", "shear3"), values["shear"]):
            node.parm(name).set(value)
        for name in ("px", "py", "pz", "prx", "pry", "prz"):
            parm = node.parm(name)
            if parm is not None:
                parm.set(0.0)


def createViewerStateTemplate():
    template = hou.ViewerStateTemplate(
        STATE_NAME,
        STATE_LABEL,
        hou.sopNodeTypeCategory(),
    )
    template.bindFactory(ThreePointLineState)
    template.bindGeometrySelector(
        "Hold Shift: pick 0=INITIAL, 1=FORWARD, 2=PLANE; press Enter",
        geometry_types=[hou.geometryType.Points],
        quick_select=False,
        auto_start=True,
        toolbox=True,
        use_existing_selection=False,
        consume_selection=True,
        allow_other_sops=True,
        ordered=True,
        secure_selection=hou.secureSelectionOption.Off,
        name="target_points",
    )
    return template


def register():
    try:
        hou.ui.registerViewerState(createViewerStateTemplate())
    except hou.OperationFailed as exc:
        if STATE_NAME not in str(exc):
            raise


def run():
    global START_TARGET_OBJ_PATH
    register()
    scene_viewer = hou.ui.paneTabOfType(hou.paneTabType.SceneViewer)
    if scene_viewer is None:
        raise hou.Error("Open a Scene Viewer before starting the aligner.")
    nodes = scene_viewer.selectObjects(
        prompt="Select the object to orient and move",
        quick_select=False,
        use_existing_selection=False,
        allow_multisel=False,
        allowed_types=("geo",),
        label="Object to Align",
    )
    if len(nodes) != 1:
        return
    target_obj = nodes[0]
    target_sop = target_obj.displayNode()
    if target_sop is None:
        raise hou.Error("The selected geometry object has no display SOP.")
    START_TARGET_OBJ_PATH = target_obj.path()
    scene_viewer.setPwd(target_obj)
    scene_viewer.setCurrentNode(target_sop, pick_node=True)
    scene_viewer.setCurrentState(STATE_NAME)
