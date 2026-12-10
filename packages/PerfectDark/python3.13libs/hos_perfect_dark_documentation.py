"""Open the HOS Perfect Dark Utilities guide."""

import os

import hou


def run():
    package_dir = os.path.dirname(os.path.dirname(__file__))
    guide_path = os.path.join(package_dir, "UTILITIES.md")
    if not os.path.isfile(guide_path):
        hou.ui.displayMessage(
            "The Perfect Dark Utilities guide was not found:\n{}".format(guide_path),
            severity=hou.severityType.Error,
        )
        return
    try:
        os.startfile(guide_path)
    except OSError as exc:
        hou.ui.displayMessage(
            "Could not open the Perfect Dark Utilities guide:\n{}".format(exc),
            severity=hou.severityType.Error,
        )
