"""Executed by a separate Hython process. Never save the loaded scene."""
from pathlib import Path
import sys
import traceback
from contextlib import suppress

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hou
from hos_headless_render import adapters, inspection, validation
from hos_headless_render.job import read_json, write_json, stamp


def execute(job, report):
    validation.validate(job)
    try:
        hou.hipFile.load(Path(job["hip"]).as_posix(), suppress_save_prompt=True)
    except hou.LoadWarning as warning:
        if not job["ignore"]:
            raise
        report("loading", str(warning))
    if job["action"] == "inspect":
        report("done", "Scene inspected", **inspection.inspect_scene())
        return
    hou.setFrame(job["frame"])
    node = hou.node(job["node"])
    info = adapters.describe(node)
    if not info or info["renderer"] != job["renderer"]:
        raise ValueError("Render node missing or renderer changed")
    driver = adapters.render_driver(node)
    if node.isBypassed() or driver.isBypassed() or driver.isLocked():
        raise ValueError("Render node is bypassed or locked")
    frames = job["frames"]
    effective = frames or info["frames"]
    if effective:
        hou.setFrame(effective[0])
    path = adapters.apply_output(node, info, job["output"])
    if info["renderer"] == adapters.OCTANE_USD and job.get("log"):
        verbose = driver.parm("verbose")
        if verbose and not verbose.eval():
            verbose.set(3, follow_parm_reference=False)
    if driver is not node:
        if not node.evalParm("RS_outputEnable"):
            raise ValueError("Enable Image File Output on the Solaris Redshift node")
        if not info["safe"]:
            path = None
        node = driver
    if path:
        if path.resolve() == Path(job["hip"]).resolve():
            raise ValueError("Image path points to the source scene")
        path.parent.mkdir(parents=True, exist_ok=True)
    # Classic Redshift may add a suffix or change the extension itself.
    expected = path if effective else None
    if info["renderer"] == adapters.OCTANE_USD and info["safe"] and not expected:
        raise ValueError("Specify a frame range to verify the Octane image")
    if expected and info["key"] == "RS_outputFileNamePrefix":
        settings = hou.node(job["node"])
        fmt = settings.parm("RS_outputFileFormat")
        suffix = settings.parm("RS_outputBeautyAOVSuffix")
        if not fmt or not suffix or suffix.evalAsString() or (
                fmt.evalAsString().lower() != expected.suffix.lower()):
            expected = None
    if expected:
        report("loading", f"Expected first image: {expected}")
    before = stamp(expected) if expected and expected.is_file() else None

    def image_written():
        if not expected or not expected.is_file():
            return False
        current = stamp(expected)
        return current[0] > 0 and current != before

    report("ready", f"Loaded {node.path()} • {info['renderer']} • {frames or 'node range'}")

    def completed(rop, event, time):
        # Exceptions escaping a HOM event handler abort the entire ROP sequence.
        try:
            if event == hou.ropRenderEventType.PostFrame and not rop.errors() and image_written():
                report("frame_complete", f"Completed frame {hou.timeToFrame(time):g}")
        except Exception:
            with suppress(Exception):
                print("[warning] Frame progress update failed. Continuing render.",
                      file=sys.stderr, flush=True)
                traceback.print_exc()

    node.addRenderEventCallback(completed)
    try:
        node.render(frame_range=tuple(frames or ()), verbose=True, output_progress=True)
    finally:
        node.removeRenderEventCallback(completed)
    if node.errors():
        raise RuntimeError("\n".join(node.errors()))
    if expected and not image_written():
        warnings = "\n".join(node.warnings())
        raise RuntimeError(f"No new image found at the expected path: {expected}\n{warnings}")
    report("done", "Render finished" if expected else "ROP finished. Image path unverified.",
           verified=bool(expected))


def main(file):
    root = file.parent
    job = read_json(file)
    console = None
    if job.get("console") and job["action"] == "render" and not sys.stdout.isatty():
        try:
            console = open("CONOUT$", "w", encoding="utf8")
        except OSError:
            pass

    def report(state, message, **data):
        line = f"[{state}] {message}"
        print(line, flush=True)
        if console:
            print(line, file=console, flush=True)
        if job.get("log"):
            with (root / "render.log").open("a", encoding="utf8") as log:
                print(line, file=log)
        write_json(root / "status.json", dict(state=state, message=message, **data))

    try:
        report("loading", job["hip"])
        execute(job, report)
    except Exception:
        report("error", traceback.format_exc())
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
