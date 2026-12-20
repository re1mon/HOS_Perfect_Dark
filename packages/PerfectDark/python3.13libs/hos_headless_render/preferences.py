from pathlib import Path
import hou
from .job import read_json, write_json


def path():
    return Path(hou.homeHoudiniDirectory()) / "PerfectDark" / "headless_render.json"


def load():
    try:
        data = read_json(path())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save(values):
    write_json(path(), values if values["remember"] else {"remember": False})
