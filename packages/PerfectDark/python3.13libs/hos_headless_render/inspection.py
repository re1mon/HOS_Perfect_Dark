import hou
from .adapters import describe


def inspect_scene():
    nodes, warnings = [], []
    for node in hou.node("/").allSubChildren(recurse_in_locked_nodes=False):
        try:
            info = describe(node)
            if info:
                nodes.append(info)
        except Exception as exc:
            warnings.append(f"{node.path()}: {exc}")
    return dict(nodes=nodes, warnings=warnings, frame=hou.frame())
