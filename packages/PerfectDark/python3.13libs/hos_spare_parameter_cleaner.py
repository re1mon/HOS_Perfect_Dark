"""HOS HDA Spare Parameter Cleaner.

Repairs selected HDA instances by removing their local spare parameters after
an explicit confirmation. This mirrors Houdini's "Destroy All Spare
Parameters" response to a modified parameter-layout warning. Digital asset
definitions are never edited.
"""

import hou


_TITLE = "HOS HDA Spare Parameter Cleaner"


def _selected_hda_spares():
    """Return (HDA instance, spare parameters) pairs for selected nodes."""
    results = []
    for node in hou.selectedNodes():
        if node.type().definition() is None:
            continue
        spare_parameters = tuple(node.spareParms())
        if spare_parameters:
            results.append((node, spare_parameters))
    return results


def run():
    """Inspect and optionally remove spare parameters on selected nodes."""
    selected_nodes = hou.selectedNodes()
    if not selected_nodes:
        hou.ui.displayMessage(
            "Select one or more nodes first.",
            title=_TITLE,
        )
        return

    findings = _selected_hda_spares()
    if not findings:
        hou.ui.displayMessage(
            f"Scanned {len(selected_nodes)} selected node(s).\n\n"
            "No local spare parameters were found on the selected HDA instances.\n\n"
            "Select the HDA instances named in Houdini's parameter-layout warning.",
            title=_TITLE,
        )
        return

    lines = []
    total_parameters = 0
    for node, spare_parameters in findings:
        lines.append(f"{node.path()} ({len(spare_parameters)} parameter(s))")
        lines.extend(f"  - {parm.name()} — {parm.description()}" for parm in spare_parameters)
        total_parameters += len(spare_parameters)

    message = (
        f"Found {total_parameters} local spare parameter(s) on {len(findings)} selected node(s).\n\n"
        + "\n".join(lines)
        + "\n\nThis mirrors Houdini's 'Destroy All Spare Parameters' action.\n"
        "Only local spare parameters on the selected HDA instances will be removed.\n"
        "The shared HDA definition will not be changed."
    )
    choice = hou.ui.displayCustomConfirmation(
        message,
        buttons=("Remove spare parameters", "Cancel"),
        severity=hou.severityType.Warning,
        default_choice=1,
        close_choice=1,
        title=_TITLE,
    )
    if choice != 0:
        hou.ui.displayMessage("No spare parameters were removed.", title=_TITLE)
        return

    removed_nodes = []
    errors = []
    with hou.undos.group("HOS Remove Spare Parameters"):
        for node, spare_parameters in findings:
            try:
                node.removeSpareParms()
                removed_nodes.append(f"{node.path()} ({len(spare_parameters)})")
            except hou.Error as error:
                errors.append(f"{node.path()}: {error}")

    result = f"Removed spare parameters from {len(removed_nodes)} node(s)."
    if errors:
        result += "\n\nErrors:\n" + "\n".join(errors)
    result += "\n\nThe shared HDA definition was not changed. Use Houdini Undo if needed."
    hou.ui.displayMessage(result, title=_TITLE)
