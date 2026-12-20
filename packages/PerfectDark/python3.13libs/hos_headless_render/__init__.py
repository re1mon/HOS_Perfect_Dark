"""HOS Headless Render shelf entry point. Keep worker imports Qt-free."""
_dialog = None


def run():
    from .ui import Dialog
    global _dialog
    if _dialog is None:
        _dialog = Dialog()
    if not _dialog.isVisible():
        _dialog.current()
    _dialog.show()
    _dialog.raise_()
    _dialog.activateWindow()
