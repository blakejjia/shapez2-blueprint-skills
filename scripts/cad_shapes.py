"""Four-quadrant shape probes. Reject cases requiring unmodelled physics."""

import re

from cad import CCW, CW, HALF

PROBE = "CrRgSbWy"


def transform(op, a, b=None, color=None):
    for code in [a] + ([b] if b is not None else []):
        if not re.fullmatch(
            r"(?:(?:[CRSWc][urgbcmyw]|P-|--){4}:)*(?:[CRSWc][urgbcmyw]|P-|--){4}", code
        ):
            raise ValueError(f"Invalid shape {code}")
    layers = a.split(":")
    if op == "identity":
        return a
    if op in ("cw", "ccw", "half"):
        n = {"cw": 2, "ccw": 6, "half": 4}[op]
        return ":".join(s[-n:] + s[:-n] for s in layers)
    if op in ("paint", "crystal") and color not in list("rgbcmyw"):
        raise NotImplementedError("Supply fluid color")
    if op == "paint":
        return ":".join(
            re.sub(r"([CRSW]).", lambda m: m[1] + color, layers[-1])
            if i == len(layers) - 1
            else s
            for i, s in enumerate(layers)
        )
    if op == "crystal":
        return ":".join(
            "".join(
                "c" + color if s[i : i + 2] in ("--", "P-") else s[i : i + 2]
                for i in range(0, 8, 2)
            )
            for s in layers
        )
    if (
        "P-" in a
        or "c" in a[::2]
        or len(layers) > 1
        or (b and (":" in b or "P-" in b or "c" in b[::2]))
    ):
        raise NotImplementedError("Advanced gravity or fracture")
    if op == "east":
        return a[:4] + "----"
    if op == "west":
        return "----" + a[4:]
    if op == "pin":
        return "".join("--" if a[i] == "-" else "P-" for i in range(0, 8, 2)) + ":" + a
    if op == "swap" and b:
        return a[:4] + b[4:]
    if op == "stack" and b:
        if "--" not in a or "--" not in b:
            return a + ":" + b
        if all(a[i] == "-" or b[i] == "-" for i in range(0, 8, 2)):
            return "".join(
                a[i : i + 2] if a[i] != "-" else b[i : i + 2] for i in range(0, 8, 2)
            )
    raise NotImplementedError(op)


def process(t, args, n, color):
    a = args[0]
    if t.startswith(("Belt", "Lift", "Splitter", "Merger")):
        return a
    if t.startswith("CutterHalf"):
        return transform("east", a)
    if t.startswith("Cutter"):
        return transform("east" if n == 1 else "west", a)
    if t.startswith("HalvesSwapper"):
        return transform("swap", args[n], args[1 - n])
    if t.startswith(("StackerStraight", "StackerDefault")):
        return transform("stack", a, args[1])
    for prefix, op in [
        ("Painter", "paint"),
        ("CrystalGenerator", "crystal"),
        ("PinPusher", "pin"),
        ("HalfDestroyer", "east"),
    ]:
        if t.startswith(prefix):
            return transform(op, a, color=color)
    return transform({CW: "cw", CCW: "ccw", HALF: "half"}.get(t, t), a)
