"""Three-point alignment math for Houdini tools.

This module deliberately has no Houdini import at module load time.  The
frame-building and point-transform code can therefore be tested outside
Houdini, while a future shelf tool or viewer state can use the same code.

The three points are interpreted as:

    p0: origin/contact point
    p1: forward reference point
    p2: up/Y reference point

The resulting frame is orthonormalized, so slightly imperfect scan points do
not introduce scale or shear into the alignment.
"""

from __future__ import annotations

from math import sqrt


EPSILON = 1.0e-8


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def _mul(a, scalar):
    return tuple(x * scalar for x in a)


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _length(vector):
    return sqrt(_dot(vector, vector))


def _normalize(vector, label):
    length = _length(vector)
    if length <= EPSILON:
        raise ValueError(f"The {label} reference points are too close together.")
    return _mul(vector, 1.0 / length)


def _project_onto_plane(vector, normal):
    return _sub(vector, _mul(normal, _dot(vector, normal)))


def build_frame(p0, p1, p2):
    """Return an orthonormal frame as ``(origin, right, up, forward)``.

    The forward reference is treated as the primary direction.  The up/Y
    reference is projected onto the plane perpendicular to forward, which
    prevents a point chosen on a sloped surface from introducing tilt while
    preserving the artist's intended forward direction.
    """
    origin = tuple(float(value) for value in p0)
    forward = _normalize(_sub(p1, origin), "forward")
    up_hint = _project_onto_plane(_sub(p2, origin), forward)
    up = _normalize(up_hint, "up/Y")
    right = _normalize(_cross(forward, up), "frame")
    up = _normalize(_cross(right, forward), "frame")
    return origin, right, up, forward


def build_point_frame(p0, p1, p2):
    """Build an orthonormal frame from an ordered three-point selection.

    The first point is the snap/origin point.  The second point defines the
    primary X direction.  The third point defines the plane from which Z and
    then Y are derived.
    """
    origin = tuple(float(value) for value in p0)
    x_axis = _normalize(_sub(p1, origin), "first line")
    z_axis = _normalize(_cross(x_axis, _sub(p2, origin)), "third line")
    y_axis = _normalize(_cross(z_axis, x_axis), "second axis")
    return origin, x_axis, y_axis, z_axis


def line_pair_frames(target_points, reference_points):
    """Return the target and destination frames from three line endpoints."""
    if len(target_points) != 3 or len(reference_points) != 3:
        raise ValueError("Three target and three destination points are required.")
    return build_point_frame(*target_points), build_point_frame(*reference_points)


def _frame_coordinates(point, frame):
    origin, right, up, forward = frame
    offset = _sub(point, origin)
    return _dot(offset, right), _dot(offset, up), _dot(offset, forward)


def _frame_point(coordinates, frame):
    origin, right, up, forward = frame
    x, y, z = coordinates
    return _add(origin, _add(_mul(right, x), _add(_mul(up, y), _mul(forward, z))))


def align_point(point, source_frame, target_frame, scale=1.0):
    """Map one point from the source frame into the target frame."""
    coordinates = _mul(_frame_coordinates(point, source_frame), scale)
    return _frame_point(coordinates, target_frame)


def align_points(points, source_points, target_points, scale_mode="none"):
    """Transform an iterable of points using corresponding three-point frames.

    ``scale_mode`` may be ``"none"`` or ``"match_forward"``.  The latter
    matches the source and target distances from p0 to p1.
    """
    source_frame = build_frame(*source_points)
    target_frame = build_frame(*target_points)
    scale = 1.0
    if scale_mode == "match_forward":
        source_length = _length(_sub(source_points[1], source_points[0]))
        target_length = _length(_sub(target_points[1], target_points[0]))
        if source_length <= EPSILON:
            raise ValueError("The source forward reference has zero length.")
        scale = target_length / source_length
    elif scale_mode != "none":
        raise ValueError(f"Unknown scale mode: {scale_mode}")
    return [align_point(point, source_frame, target_frame, scale) for point in points]

def ground_target_points(source_points, ground_y=0.0, forward_axis="z"):
    """Create a world-space target frame for ground alignment.

    The source contact point keeps its X/Z location and is placed at
    ``ground_y``.  Its source forward direction is projected onto the world
    ground plane, preserving yaw while making world +Y the up axis.
    """
    source_frame = build_frame(*source_points)
    origin, _, _, forward = source_frame
    forward = _normalize((forward[0], 0.0, forward[2]), "ground forward")
    if forward_axis == "-z":
        forward = _mul(forward, -1.0)
    elif forward_axis != "z":
        raise ValueError(f"Unknown forward axis: {forward_axis}")
    target_origin = (origin[0], float(ground_y), origin[2])
    target_up = (0.0, 1.0, 0.0)
    target_right = _normalize(_cross(forward, target_up), "ground frame")
    target_forward = _normalize(_cross(target_up, target_right), "ground frame")
    return target_origin, target_right, target_up, target_forward


def align_points_to_ground(points, source_points, ground_y=0.0, forward_axis="z", scale=1.0):
    """Align points to the Houdini world ground using one source frame."""
    source_frame = build_frame(*source_points)
    target_frame = ground_target_points(source_points, ground_y, forward_axis)
    return [align_point(point, source_frame, target_frame, scale) for point in points]
