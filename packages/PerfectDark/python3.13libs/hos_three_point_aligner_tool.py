"""Shelf entry point for the HOS three-point aligner."""

import importlib.util
import os
import sys


def _load_project_module(name, filename):
    module_path = os.path.join(os.path.dirname(__file__), filename)
    spec = importlib.util.spec_from_file_location(name, module_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def run():
    # Force the shelf tool to use this project's current files instead of a
    # module cached by an earlier Houdini session.
    _load_project_module("hos_three_point_aligner", "hos_three_point_aligner.py")
    state = _load_project_module(
        "hos_three_point_viewer_state", "hos_three_point_viewer_state.py"
    )
    state.run()
