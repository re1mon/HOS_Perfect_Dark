"""HOS Path Validator.

Read-only inspection of file-reference parameters on selected nodes.
"""

from pathlib import Path

import hou


_TITLE = "HOS Path Validator"
_MAX_DETAIL_LINES = 80


def _status_for_path(path_text):
    """Return (status, resolved_path) without changing the parameter."""
    if not path_text:
        return "EMPTY", ""

    if path_text.startswith(("opdef:", "http://", "https://")):
        return "NON-FILESYSTEM", path_text

    if "$" in path_text or "`" in path_text:
        return "UNRESOLVED", path_text

    try:
        path = Path(path_text)
    except (OSError, ValueError):
        return "INVALID", path_text

    return ("VALID" if path.exists() else "MISSING"), str(path)


def _file_parameters(node):
    """Yield file-reference parameters on a node."""
    for parm in node.parms():
        template = parm.parmTemplate()
        if template.type() != hou.parmTemplateType.String:
            continue
        if template.stringType() != hou.stringParmType.FileReference:
            continue
        yield parm


def run():
    """Validate file-reference parameters on selected nodes."""
    selected_nodes = hou.selectedNodes()
    if not selected_nodes:
        hou.ui.displayMessage("Select one or more nodes first.", title=_TITLE)
        return

    findings = []
    for node in selected_nodes:
        for parm in _file_parameters(node):
            try:
                value = parm.evalAsString()
            except hou.Error as error:
                findings.append((node.path(), parm.name(), "ERROR", str(error)))
                continue
            status, resolved = _status_for_path(value)
            findings.append((node.path(), parm.name(), status, resolved))

    if not findings:
        hou.ui.displayMessage(
            f"Scanned {len(selected_nodes)} selected node(s).\n\n"
            "No file-reference parameters were found.",
            title=_TITLE,
        )
        return

    counts = {}
    for _, _, status, _ in findings:
        counts[status] = counts.get(status, 0) + 1

    summary = ", ".join(f"{status}: {count}" for status, count in sorted(counts.items()))
    lines = [f"Scanned {len(selected_nodes)} selected node(s).", f"File references: {len(findings)}", summary, ""]
    for node_path, parm_name, status, resolved in findings[:_MAX_DETAIL_LINES]:
        lines.append(f"[{status}] {node_path}  →  {parm_name}")
        if resolved:
            lines.append(f"    {resolved}")
    if len(findings) > _MAX_DETAIL_LINES:
        lines.append(f"... and {len(findings) - _MAX_DETAIL_LINES} more reference(s)")

    hou.ui.displayMessage("\n".join(lines), title=_TITLE)
