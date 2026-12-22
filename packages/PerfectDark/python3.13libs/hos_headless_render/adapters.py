"""Houdini 22 renderer bindings. Never identify ROPs by instance name."""
from pathlib import Path
import hou

CLASSIC = "Redshift — Classic"
RS = "Redshift — Solaris"
OCTANE = "Octane — Classic"
OCTANE_USD = "Octane — Solaris"
CPU = "Karma CPU — Solaris"
XPU = "Karma XPU — Solaris"
DELEGATES = {"HdRedshiftRendererPlugin": RS, "BRAY_HdKarma": CPU,
             "HdOctaneRendererPlugin": OCTANE_USD,
             "BRAY_HdKarmaXPU": XPU}


def raw(parm):
    if parm is None:
        raise ValueError("Missing output parameter")
    try:
        return parm.unexpandedString()
    except hou.OperationFailed:
        return parm.evalAsString()


def usd_info(node, *, check_camera=False):
    delegate = node.evalParm("renderer")
    source = node.parm("loppath").evalAsNode()
    if source is None and node.inputs():
        source = node.inputs()[0]
    if source is None or not hasattr(source, "stage"):
        raise ValueError("Connect a LOP stage or specify a LOP path")
    stage = source.stage()
    if not stage:
        raise ValueError("Stage could not cook")
    path = node.evalParm("rendersettings") or stage.GetMetadata("renderSettingsPrimPath")
    settings = ([stage.GetPrimAtPath(str(path))] if path else
                [p for p in stage.Traverse() if p.GetTypeName() == "RenderSettings"])
    if len(settings) != 1 or not settings[0] or settings[0].GetTypeName() != "RenderSettings":
        raise ValueError("Select one RenderSettings prim on the USD ROP")
    prim = settings[0]
    if delegate == "default_delegate":
        delegate = prim.GetAttribute("husk:default_delegate").Get()
    if delegate not in DELEGATES:
        raise ValueError("Choose Karma, Redshift or Octane on the USD Render ROP")
    targets = prim.GetRelationship("products").GetForwardedTargets()
    products = []
    for target in targets:
        product = stage.GetPrimAtPath(target)
        if not product:
            raise ValueError(f"Missing render product {target}")
        if check_camera and delegate == "HdOctaneRendererPlugin":
            override_camera = node.parm("override_camera")
            override_path = override_camera.evalAsString() if override_camera else ""
            cameras = ([override_path] if override_path else
                       product.GetRelationship("camera").GetForwardedTargets() or
                       prim.GetRelationship("camera").GetForwardedTargets())
            for camera in cameras:
                camera_prim = stage.GetPrimAtPath(camera)
                if not camera_prim or camera_prim.GetTypeName() != "Camera":
                    available = [str(p.GetPath()) for p in stage.Traverse()
                                 if p.GetTypeName() == "Camera"]
                    raise ValueError(
                        f"Octane camera {camera} is missing or invalid at frame {hou.frame():g}. "
                        f"Available cameras: {', '.join(available[:10]) or 'none'}. "
                        "Set Camera on the Octane LOP or restore its source.")
        products.append(str(product.GetAttribute("productName").Get(hou.frame()) or ""))
    override = raw(node.parm("outputimage"))
    return DELEGATES[delegate], "outputimage", override or " | ".join(products), len(targets) == 1


def render_driver(node):
    """Resolve the Redshift Solaris asset without relying on child names."""
    if isinstance(node, hou.LopNode) and node.type().nameComponents()[2] == "redshift":
        if node.isDelayedDefinition():
            node.syncDelayedDefinition()
        drivers = [child for child in node.children()
                   if isinstance(child, hou.RopNode)
                   and child.type().nameComponents()[2] == "usdrender_rop"
                   and child.evalParm("renderer") == "HdRedshiftRendererPlugin"]
        if len(drivers) != 1:
            raise ValueError("Expected one Redshift USD Render ROP inside the asset")
        return drivers[0]
    return node


def describe(node):
    driver = render_driver(node)
    if not isinstance(driver, hou.RopNode):
        return
    kind = node.type().nameComponents()[2]
    safe = True
    if driver is not node:
        renderer, key = RS, "RS_outputFileNamePrefix"
        output = raw(node.parm(key))
        if driver.evalParm("outputimage"):
            output, safe = raw(driver.parm("outputimage")), False
    elif kind == "Redshift_ROP":
        renderer, key = CLASSIC, "RS_outputFileNamePrefix"
        output = raw(node.parm(key))
    elif kind == "Octane_ROP":
        renderer, key = OCTANE, "HO_img_fileName"
        output = raw(node.parm(key))
    elif kind == "karma":
        renderer = {"cpu": CPU, "xpu": XPU}[node.evalParm("engine")]
        key = "picture"
        output = raw(node.parm(key))
    elif kind in ("usdrender", "usdrender_rop"):
        renderer, key, output, safe = usd_info(node)
    else:
        return
    mode = node.parm("trange").evalAsString()
    frames = list(node.parmTuple("f").eval())
    if mode == "off":
        frames = [hou.frame(), hou.frame(), 1]
    elif mode == "stage":
        source = driver.parm("loppath").evalAsNode() if driver.parm("loppath") else None
        if not source and node.inputs():
            source = node.inputs()[0]
        if source and hasattr(source, "stage"):
            stage = source.stage()
            frames[:2] = [stage.GetStartTimeCode(), stage.GetEndTimeCode()]
        else:
            frames = None
    return dict(path=node.path(), renderer=renderer, key=key, output=output,
                safe=safe, frames=frames, mode=mode)


def apply_output(node, info, override):
    if info["renderer"] == OCTANE_USD:
        # Validate the composed stage at the first job frame, before launching husk.
        _, _, template, single = usd_info(node, check_camera=True)
    if override:
        if not info["safe"]:
            raise ValueError("Output override requires exactly one render product")
        parm = node.parm(info["key"])
        if info["key"] == "picture" and node.parm("outputcheckpoint"):
            # Karma can retain a separate checkpoint path derived from the original image.
            Path(parm.evalAsString()).parent.mkdir(parents=True, exist_ok=True)
        parm.deleteAllKeyframes()
        parm.set(override, follow_parm_reference=False)
    if info["renderer"] in (CLASSIC, OCTANE):
        octane = info["renderer"] == OCTANE
        switches = (("HO_img_enable", 1), ("HO_renderToMPlay", 0)) if octane else (
            ("RS_outputEnable", 1), ("RS_renderToMPlay", 0))
        for name, value in switches:
            parm = node.parm(name)
            if octane and parm is None:
                raise ValueError(f"Missing Octane output control: {name}")
            if parm:
                parm.deleteAllKeyframes()
                parm.set(value, follow_parm_reference=False)
    if info["renderer"] == OCTANE_USD and not override and info["safe"]:
        # Re-read time-sampled products after the worker sets the first frame.
        path = hou.text.expandString(template)
        if (not single or not Path(path).is_absolute() or "$" in path
                or Path(path).suffix.lower() in ("", ".hip", ".hiplc", ".hipnc")):
            raise ValueError(f"Set an absolute Octane image output with an extension: {path}")
        return Path(path)
    if override or info["key"] != "outputimage":
        path = node.evalParm(info["key"])
        if not path or "$" in path or Path(path).suffix.lower() in (".hip", ".hiplc", ".hipnc"):
            raise ValueError(f"Invalid image path: {path}")
        return Path(path)
