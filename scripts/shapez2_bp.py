#!/usr/bin/env python3
"""Standalone Shapez 2 Blueprint Runtime (pure Python stdlib).

Supports:
- Codec: SHAPEZ2-1- through SHAPEZ2-4- (V1032..V1137), .spz2bp files
- Catalog: loads references/data/buildings.json & islands.json with friendly aliases
- Geometry: CW rotation, footprints, nested platform (9.5, 9.5) coordinate transform
- Config encoders/decoders: Label, ConstantSignal, Producers, Button, CompareGate, Rails, Train lanes
- Builder & Platform API: place, line, belt_path, repeat, label, signal
- Recipe JSON builder & multi-level Validation Engine (syntax, geometry, connectivity, V1122 compat)
- Pure-stdlib SVG visual preview
- Machine-readable CLI
"""

from __future__ import annotations

import argparse
import base64
import gzip
import html
import json
import math
import struct
import sys
from pathlib import Path
from typing import Any

ISLAND_SIZE = 20
PLATFORM_CENTER = 9.5

DEFAULT_VERSION = 1137
DEFAULT_MAJOR = 4

V1137_ONLY_BUILDINGS = {
    "Display2x2InternalVariant",
    "Display2x2InternalVariantMirrored",
    "Display3x3InternalVariant",
    "Display3x3InternalVariantMirrored",
    "VirtualRotatorCCWInternalVariant",
}

V1137_ONLY_ISLANDS = {
    "Layout_TrainSpacerStraightShape",
    "Layout_TrainSpacerStraightFluid",
    "Layout_TrainSpacerBentShape",
    "Layout_TrainSpacerBentFluid",
}

DIR_MAP: dict[str | int, int] = {
    0: 0, "east": 0, "e": 0, "+x": 0, "right": 0,
    1: 1, "south": 1, "s": 1, "+y": 1, "down": 1,
    2: 2, "west": 2, "w": 2, "-x": 2, "left": 2,
    3: 3, "north": 3, "n": 3, "-y": 3, "up": 3,
}

DIR_VEC = {0: (1, 0), 1: (0, 1), 2: (-1, 0), 3: (0, -1)}
DIR_NAME = {0: "east", 1: "south", 2: "west", 3: "north"}

BUILDING_ALIASES: dict[str, str] = {
    "belt": "BeltDefaultForwardInternalVariant",
    "belt_forward": "BeltDefaultForwardInternalVariant",
    "belt_left": "BeltDefaultLeftInternalVariant",
    "belt_right": "BeltDefaultLeftInternalVariantMirrored",
    "belt_launcher": "BeltPortSenderInternalVariant",
    "belt_catcher": "BeltPortReceiverInternalVariant",
    "splitter": "Splitter1To2LInternalVariant",
    "splitter_left": "Splitter1To2LInternalVariant",
    "splitter_right": "Splitter1To2LInternalVariantMirrored",
    "splitter_t": "SplitterTShapeInternalVariant",
    "splitter_3": "Splitter1To3InternalVariant",
    "merger": "Merger2To1LInternalVariant",
    "merger_left": "Merger2To1LInternalVariant",
    "merger_right": "Merger2To1LInternalVariantMirrored",
    "merger_t": "MergerTShapeInternalVariant",
    "merger_3": "Merger3To1InternalVariant",
    "lift_up": "Lift1UpForwardInternalVariant",
    "lift_down": "Lift1DownForwardInternalVariant",
    "rotator_cw": "RotatorOneQuadInternalVariant",
    "rotator_ccw": "RotatorOneQuadCCWInternalVariant",
    "rotator_180": "RotatorHalfInternalVariant",
    "cutter": "CutterDefaultInternalVariant",
    "cutter_mirrored": "CutterDefaultInternalVariantMirrored",
    "half_cutter": "CutterHalfInternalVariant",
    "stacker": "StackerStraightInternalVariant",
    "stacker_bent": "StackerDefaultInternalVariant",
    "painter": "PainterDefaultInternalVariant",
    "painter_mirrored": "PainterDefaultInternalVariantMirrored",
    "mixer": "MixerDefaultInternalVariant",
    "pin_pusher": "PinPusherDefaultInternalVariant",
    "swapper": "HalvesSwapperDefaultInternalVariant",
    "trash": "TrashDefaultInternalVariant",
    "pipe": "PipeForwardInternalVariant",
    "pipe_left": "PipeLeftInternalVariant",
    "pipe_right": "PipeLeftInternalVariantMirrored",
    "pipe_launcher": "FluidPortSenderInternalVariant",
    "pipe_catcher": "FluidPortReceiverInternalVariant",
    "wire": "WireDefaultForwardInternalVariant",
    "wire_left": "WireDefaultLeftInternalVariant",
    "wire_right": "WireDefaultLeftInternalVariantMirrored",
    "label": "LabelDefaultInternalVariant",
    "signal": "ConstantSignalDefaultInternalVariant",
    "button": "ButtonDefaultInternalVariant",
    "compare": "LogicGateCompareInternalVariant",
    "item_producer": "SandboxItemProducerDefaultInternalVariant",
    "fluid_producer": "SandboxFluidProducerDefaultInternalVariant",
}

ISLAND_ALIASES: dict[str, str] = {
    "1x1": "Foundation_1x1",
    "1x2": "Foundation_1x2",
    "1x3": "Foundation_1x3",
    "2x2": "Foundation_2x2",
    "2x3": "Foundation_2x3",
    "3x3": "Foundation_3x3",
    "l3": "Foundation_L3",
    "t4": "Foundation_T4",
    "c5": "Foundation_C5",
}

COMPARE_MODES: dict[str | int, int] = {
    1: 1, "==": 1, "eq": 1, "equal": 1,
    2: 2, ">=": 2, "ge": 2, "gte": 2,
    3: 3, ">": 3, "gt": 3,
    4: 4, "<": 4, "lt": 4,
    5: 5, "<=": 5, "le": 5, "lte": 5,
    6: 6, "!=": 6, "ne": 6, "neq": 6,
}

VALID_FLUID_COLORS_V1122 = set("rgbcmywu")
VALID_FLUID_COLORS_V1137 = set("rgbcmywuk")


def parse_direction(d: str | int) -> int:
    if isinstance(d, int):
        if d in (0, 1, 2, 3):
            return d
        raise ValueError(f"Direction integer must be 0..3, got {d}")
    key = str(d).strip().lower()
    if key in DIR_MAP:
        return DIR_MAP[key]
    raise ValueError(f"Unknown direction: {d!r}")


# ---------------------------------------------------------------------------
# Codec
# ---------------------------------------------------------------------------

def normalize_code(code: str, strict: bool = False) -> str:
    s = code.strip()
    if not s.startswith("SHAPEZ2-"):
        raise ValueError("Blueprint code must start with 'SHAPEZ2-'")
    if not s.endswith("$"):
        if strict:
            raise ValueError("Blueprint code missing mandatory '$' suffix")
        s += "$"
    return s


def decode(code: str, strict: bool = False) -> dict[str, Any]:
    s = normalize_code(code, strict=strict)
    body = s[:-1]
    parts = body.split("-")
    if len(parts) != 3 or parts[0] != "SHAPEZ2":
        raise ValueError("Invalid envelope: expected 'SHAPEZ2-<major>-<payload>$'")
    try:
        major = int(parts[1])
    except ValueError as exc:
        raise ValueError(f"Invalid major version: {parts[1]!r}") from exc
    try:
        compressed = base64.b64decode(parts[2], validate=True)
    except Exception as exc:
        raise ValueError(f"Invalid Base64 payload: {exc}") from exc
    try:
        raw_json = gzip.decompress(compressed).decode("utf-8")
    except Exception as exc:
        raise ValueError(f"Invalid gzip/UTF-8 payload: {exc}") from exc
    try:
        data = json.loads(raw_json)
    except Exception as exc:
        raise ValueError(f"Invalid JSON payload: {exc}") from exc
    if not isinstance(data, dict) or "V" not in data or "BP" not in data:
        raise ValueError("Root JSON must be an object with 'V' and 'BP' keys")
    data["_major"] = major
    return data


def _major_for_version(version: int, major: int | None = None) -> int:
    if major is not None:
        return major
    if version >= 1130:
        return 4
    if version >= 1118:
        return 3
    if version >= 1103:
        return 2
    return 1


def encode(bp_or_root: dict[str, Any], version: int | None = None, major: int | None = None) -> str:
    if "BP" in bp_or_root and "V" in bp_or_root:
        v = version if version is not None else int(bp_or_root["V"])
        m = _major_for_version(v, major if major is not None else bp_or_root.get("_major"))
        payload_obj = {"V": v, "BP": bp_or_root["BP"]}
    else:
        v = version if version is not None else DEFAULT_VERSION
        m = _major_for_version(v, major)
        payload_obj = {"V": v, "BP": bp_or_root}
    raw = json.dumps(payload_obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    compressed = gzip.compress(raw, mtime=0)
    b64 = base64.b64encode(compressed).decode("ascii")
    return f"SHAPEZ2-{m}-{b64}$"


def load_blueprint(path_or_code: str, strict: bool = False) -> dict[str, Any]:
    p = Path(path_or_code)
    if p.exists() and p.is_file():
        text = p.read_text(encoding="utf-8").strip()
        if text.startswith("{"):
            return json.loads(text)
        return decode(text, strict=strict)
    return decode(path_or_code, strict=strict)


def save_blueprint(bp_or_root: dict[str, Any], path: str | Path, version: int | None = None, major: int | None = None) -> str:
    code = encode(bp_or_root, version=version, major=major)
    Path(path).write_text(code, encoding="utf-8")
    return code


def inspect_blueprint(root: dict[str, Any]) -> dict[str, Any]:
    bp = root.get("BP", root)
    btype = bp.get("$type")
    entries = bp.get("Entries", [])
    summary: dict[str, Any] = {
        "version": root.get("V"),
        "major": root.get("_major"),
        "type": btype,
        "entry_count": len(entries),
        "icon": bp.get("Icon"),
    }
    if btype == "Island":
        island_counts: dict[str, int] = {}
        nested_buildings = 0
        building_counts: dict[str, int] = {}
        for e in entries:
            t = e.get("T", "unknown")
            island_counts[t] = island_counts.get(t, 0) + 1
            b = e.get("B")
            if isinstance(b, dict):
                for be in b.get("Entries", []):
                    nested_buildings += 1
                    bt = be.get("T", "unknown")
                    building_counts[bt] = building_counts.get(bt, 0) + 1
        summary["islands"] = island_counts
        summary["nested_building_count"] = nested_buildings
        summary["buildings"] = building_counts
    elif btype == "Building":
        building_counts = {}
        for be in entries:
            bt = be.get("T", "unknown")
            building_counts[bt] = building_counts.get(bt, 0) + 1
        summary["buildings"] = building_counts
    return summary


# ---------------------------------------------------------------------------
# Config Encoders / Decoders
# ---------------------------------------------------------------------------

def _encode_str(text: str, empty_zero: bool = False) -> bytes:
    if not text:
        return struct.pack("<h", 0 if empty_zero else -1)
    raw = text.encode("utf-8")
    return struct.pack("<h", len(raw)) + raw


def _decode_str(buf: bytes, offset: int = 0) -> tuple[str, int]:
    (length,) = struct.unpack_from("<h", buf, offset)
    offset += 2
    if length <= 0:
        return "", offset
    return buf[offset:offset + length].decode("utf-8"), offset + length


def encode_label(text: str) -> str:
    return base64.b64encode(_encode_str(text, empty_zero=True)).decode("ascii")


def decode_label(b64: str) -> str:
    raw = base64.b64decode(b64)
    text, _ = _decode_str(raw, 0)
    return text


def encode_constant_signal(
    value: Any = None,
    *,
    kind: str | None = None,
    shape: str | None = None,
    fluid: str | None = None,
) -> str:
    if shape is not None:
        raw = b"\x06\x01\x01" + _encode_str(shape)
    elif fluid is not None:
        if len(fluid) != 1 or fluid not in VALID_FLUID_COLORS_V1137:
            raise ValueError(f"Invalid fluid color code: {fluid!r}")
        raw = b"\x07\x01" + fluid.encode("ascii")
    elif kind == "empty":
        raw = b"\x00"
    elif kind == "null" or (value is None and kind is None):
        raw = b"\x01"
    elif kind == "conflict":
        raw = b"\x02"
    elif isinstance(value, bool):
        raw = b"\x05" if value else b"\x04"
    elif isinstance(value, int):
        raw = b"\x03" + struct.pack("<i", value)
    else:
        raise ValueError(f"Unsupported constant signal value: {value!r}")
    return base64.b64encode(raw).decode("ascii")


def decode_constant_signal(b64: str) -> dict[str, Any]:
    raw = base64.b64decode(b64)
    if not raw:
        return {"kind": "empty"}
    t = raw[0]
    if t == 0:
        return {"kind": "empty"}
    if t == 1:
        return {"kind": "null"}
    if t == 2:
        return {"kind": "conflict"}
    if t == 3:
        (val,) = struct.unpack_from("<i", raw, 1)
        return {"kind": "int", "value": val}
    if t == 4:
        return {"kind": "bool", "value": False}
    if t == 5:
        return {"kind": "bool", "value": True}
    if t == 6:
        shape, _ = _decode_str(raw, 3)
        return {"kind": "shape", "shape": shape}
    if t == 7:
        color = chr(raw[2]) if len(raw) >= 3 else ""
        return {"kind": "fluid", "fluid": color}
    return {"kind": "unknown", "type_byte": t, "hex": raw.hex()}


def encode_item_producer(shape: str | None) -> str:
    if not shape:
        raw = b"\x00"
    else:
        raw = b"\x01\x01" + _encode_str(shape)
    return base64.b64encode(raw).decode("ascii")


def encode_fluid_producer(color: str | None) -> str:
    if not color:
        raw = b"\x00"
    else:
        if len(color) != 1 or color not in VALID_FLUID_COLORS_V1137:
            raise ValueError(f"Invalid fluid color code: {color!r}")
        raw = b"\x01" + color.encode("ascii")
    return base64.b64encode(raw).decode("ascii")


def encode_button(pressed: bool) -> str:
    return base64.b64encode(b"\x01" if pressed else b"\x00").decode("ascii")


def encode_compare_gate(mode: str | int) -> str:
    key = mode.strip().lower() if isinstance(mode, str) else mode
    if key not in COMPARE_MODES:
        raise ValueError(f"Invalid compare mode: {mode!r}")
    return base64.b64encode(bytes([COMPARE_MODES[key]])).decode("ascii")


def encode_rail_colors(masks: list[int]) -> str:
    buf = bytearray([len(masks)])
    for m in masks:
        buf.extend(struct.pack("<I", m))
    return base64.b64encode(bytes(buf)).decode("ascii")


def encode_disabled_lanes(lanes: list[int]) -> str:
    buf = bytearray(struct.pack("<i", len(lanes)))
    for idx in lanes:
        buf.extend(struct.pack("<i", idx))
    return base64.b64encode(bytes(buf)).decode("ascii")


# ---------------------------------------------------------------------------
# Catalog & Geometry
# ---------------------------------------------------------------------------

def rotate_offset_cw(x: int, y: int, r: int) -> tuple[int, int]:
    r = r % 4
    if r == 0:
        return x, y
    if r == 1:
        return -y, x
    if r == 2:
        return -x, -y
    return y, -x


def rotate_around_center_cw(x: int, y: int, r: int, cx: float = PLATFORM_CENTER, cy: float = PLATFORM_CENTER) -> tuple[int, int]:
    dx = x - cx
    dy = y - cy
    r = r % 4
    if r == 0:
        nx, ny = dx, dy
    elif r == 1:
        nx, ny = -dy, dx
    elif r == 2:
        nx, ny = -dx, -dy
    else:
        nx, ny = dy, -dx
    return int(round(nx + cx)), int(round(ny + cy))


class Catalog:
    def __init__(self, data_dir: Path | None = None):
        if data_dir is None:
            data_dir = Path(__file__).resolve().parents[1] / "references" / "data"
        self.data_dir = data_dir
        b_path = data_dir / "buildings.json"
        i_path = data_dir / "islands.json"
        self.buildings_raw = json.loads(b_path.read_text(encoding="utf-8")) if b_path.exists() else {"variants": {}, "internalVariants": {}}
        self.islands_raw = json.loads(i_path.read_text(encoding="utf-8")) if i_path.exists() else {"islands": {}}
        self.internal_variants: dict[str, dict[str, Any]] = self.buildings_raw.get("internalVariants", {})
        self.variants: dict[str, dict[str, Any]] = self.buildings_raw.get("variants", {})
        self.islands: dict[str, dict[str, Any]] = self.islands_raw.get("islands", {})

    def resolve_building(self, name: str) -> str:
        if name in self.internal_variants:
            return name
        low = name.strip().lower()
        if low in BUILDING_ALIASES:
            return BUILDING_ALIASES[low]
        return name

    def resolve_island(self, name: str) -> str:
        if name in self.islands:
            return name
        low = name.strip().lower()
        if low in ISLAND_ALIASES:
            return ISLAND_ALIASES[low]
        return name

    def building(self, name: str) -> dict[str, Any] | None:
        return self.internal_variants.get(self.resolve_building(name))

    def island(self, name: str) -> dict[str, Any] | None:
        return self.islands.get(self.resolve_island(name))

    def search_buildings(self, query: str) -> list[dict[str, Any]]:
        q = query.strip().lower()
        results = []
        for iid, info in self.internal_variants.items():
            if q in iid.lower() or q in info.get("title", "").lower() or q in info.get("variant", "").lower():
                results.append({"id": iid, **info})
        return results

    def search_islands(self, query: str) -> list[dict[str, Any]]:
        q = query.strip().lower()
        results = []
        for iid, info in self.islands.items():
            if q in iid.lower() or q in info.get("title", "").lower():
                results.append({"id": iid, **info})
        return results

    def building_tiles(self, internal_id: str, x: int, y: int, l: int, r: int) -> list[tuple[int, int, int]]:
        info = self.building(internal_id)
        tiles = info["tiles"] if info else [[0, 0, 0]]
        out = []
        for tx, ty, tz in tiles:
            rx, ry = rotate_offset_cw(tx, ty, r)
            out.append((x + rx, y + ry, l + tz))
        return out

    def island_build_area_set(self, island_id: str, r: int) -> set[tuple[int, int]]:
        info = self.island(island_id)
        if not info or not info.get("buildAreas"):
            return set()
        allowed: set[tuple[int, int]] = set()
        for ax, ay, aw, ah in info["buildAreas"]:
            for gx in range(ax, ax + aw):
                for gy in range(ay, ay + ah):
                    rx, ry = rotate_around_center_cw(gx, gy, r)
                    allowed.add((rx, ry))
        return allowed


_DEFAULT_CATALOG: Catalog | None = None


def get_catalog() -> Catalog:
    global _DEFAULT_CATALOG
    if _DEFAULT_CATALOG is None:
        _DEFAULT_CATALOG = Catalog()
    return _DEFAULT_CATALOG


# ---------------------------------------------------------------------------
# Builder & Platform API
# ---------------------------------------------------------------------------

GROUND_ONLY = frozenset({"TrashDefaultInternalVariant"})


def layer_violation(t, layer):
    if t in GROUND_ONLY and layer != 0:
        return {"code": "GROUND_ONLY", "type": t, "layer": layer, "required_layer": 0}
    return None


def _make_building_entry(t: str, x: int, y: int, l: int, r: int, c: str | None = None) -> dict[str, Any]:
    if error := layer_violation(t, l):
        raise ValueError(error)
    entry: dict[str, Any] = {"T": t}
    if x != 0:
        entry["X"] = x
    if y != 0:
        entry["Y"] = y
    if l != 0:
        entry["L"] = l
    if r != 0:
        entry["R"] = r
    if c is not None:
        entry["C"] = c
    return entry


class _BasePlacementMixin:
    def _add_local(self, t: str, x: int, y: int, l: int, r: int, c: str | None = None) -> dict[str, Any]:
        raise NotImplementedError

    def place(self, building_type: str, x: int, y: int, *, l: int = 0, direction: str | int = 0, config: str | None = None) -> dict[str, Any]:
        cat = get_catalog()
        tid = cat.resolve_building(building_type)
        r = parse_direction(direction)
        return self._add_local(tid, int(x), int(y), int(l), r, config)

    def label(self, text: str, x: int, y: int, *, l: int = 0, direction: str | int = 0) -> dict[str, Any]:
        return self.place("label", x, y, l=l, direction=direction, config=encode_label(text))

    def signal(
        self,
        value: Any = None,
        x: int = 0,
        y: int = 0,
        *,
        l: int = 0,
        direction: str | int = 0,
        kind: str | None = None,
        shape: str | None = None,
        fluid: str | None = None,
    ) -> dict[str, Any]:
        cfg = encode_constant_signal(value, kind=kind, shape=shape, fluid=fluid)
        return self.place("signal", x, y, l=l, direction=direction, config=cfg)

    def line(self, building_type: str, start: tuple[int, int], end: tuple[int, int], *, l: int = 0, direction: str | int | None = None) -> list[dict[str, Any]]:
        x0, y0 = start
        x1, y1 = end
        if x0 != x1 and y0 != y1:
            raise ValueError(f"line() requires axis-aligned start/end, got {start} -> {end}")
        dx = 0 if x0 == x1 else (1 if x1 > x0 else -1)
        dy = 0 if y0 == y1 else (1 if y1 > y0 else -1)
        if direction is None:
            if dx > 0:
                d = 0
            elif dy > 0:
                d = 1
            elif dx < 0:
                d = 2
            else:
                d = 3
        else:
            d = parse_direction(direction)
        placed = []
        cx, cy = x0, y0
        while True:
            placed.append(self.place(building_type, cx, cy, l=l, direction=d))
            if (cx, cy) == (x1, y1):
                break
            cx += dx
            cy += dy
        return placed

    def belt_path(self, waypoints: list[tuple[int, int]], *, l: int = 0) -> list[dict[str, Any]]:
        if len(waypoints) < 2:
            raise ValueError("belt_path requires at least 2 waypoints")
        cells: list[tuple[int, int]] = [tuple(waypoints[0])]
        for wx, wy in waypoints[1:]:
            cx, cy = cells[-1]
            if cx != wx and cy != wy:
                raise ValueError(f"belt_path segments must be orthogonal: {(cx, cy)} -> {(wx, wy)}")
            dx = 0 if cx == wx else (1 if wx > cx else -1)
            dy = 0 if cy == wy else (1 if wy > cy else -1)
            while (cx, cy) != (wx, wy):
                cx += dx
                cy += dy
                cells.append((cx, cy))
        placed = []
        for idx, (cx, cy) in enumerate(cells):
            if idx == 0:
                nx, ny = cells[1]
                out_dir = _vec_to_dir(nx - cx, ny - cy)
                placed.append(self.place("belt", cx, cy, l=l, direction=out_dir))
            elif idx == len(cells) - 1:
                px, py = cells[idx - 1]
                in_dir = _vec_to_dir(cx - px, cy - py)
                placed.append(self.place("belt", cx, cy, l=l, direction=in_dir))
            else:
                px, py = cells[idx - 1]
                nx, ny = cells[idx + 1]
                in_dir = _vec_to_dir(cx - px, cy - py)
                out_dir = _vec_to_dir(nx - cx, ny - cy)
                if in_dir == out_dir:
                    placed.append(self.place("belt", cx, cy, l=l, direction=out_dir))
                elif (in_dir - 1) % 4 == out_dir:
                    placed.append(self.place("belt_left", cx, cy, l=l, direction=in_dir))
                elif (in_dir + 1) % 4 == out_dir:
                    placed.append(self.place("belt_right", cx, cy, l=l, direction=in_dir))
                else:
                    raise ValueError(f"180-degree reversal in belt_path at {(cx, cy)}")
        return placed


def _vec_to_dir(dx: int, dy: int) -> int:
    if dx == 1 and dy == 0:
        return 0
    if dx == 0 and dy == 1:
        return 1
    if dx == -1 and dy == 0:
        return 2
    if dx == 0 and dy == -1:
        return 3
    raise ValueError(f"Invalid step vector: {(dx, dy)}")


class BuildingBuilder(_BasePlacementMixin):
    def __init__(self, version: int = DEFAULT_VERSION, icon: list[str | None] | None = None):
        self.version = version
        self.icon = icon or [None, None, None, None]
        self.entries: list[dict[str, Any]] = []

    def _add_local(self, t: str, x: int, y: int, l: int, r: int, c: str | None = None) -> dict[str, Any]:
        e = _make_building_entry(t, x, y, l, r, c)
        self.entries.append(e)
        return e

    def to_dict(self) -> dict[str, Any]:
        bp: dict[str, Any] = {
            "$type": "Building",
            "Icon": {"Data": self.icon},
            "Entries": self.entries,
            "BinaryVersion": self.version,
        }
        return {"V": self.version, "BP": bp}

    def validate(self, version: int | None = None) -> dict[str, Any]:
        return validate_blueprint(self.to_dict(), target_version=version or self.version)

    def encode(self, version: int | None = None) -> str:
        return encode(self.to_dict(), version=version or self.version)

    def save(self, path: str | Path, version: int | None = None) -> str:
        return save_blueprint(self.to_dict(), path, version=version or self.version)


class PlatformBuilder(_BasePlacementMixin):
    def __init__(self, island_id: str, x: int = 0, y: int = 0, z: int = 0, rotation: int = 0, extra_s: str | None = None, version: int = DEFAULT_VERSION):
        self.island_id = get_catalog().resolve_island(island_id)
        self.x = int(x)
        self.y = int(y)
        self.z = int(z)
        self.rotation = parse_direction(rotation)
        self.extra_s = extra_s
        self.version = version
        self.entries: list[dict[str, Any]] = []

    def _add_local(self, t: str, x: int, y: int, l: int, r: int, c: str | None = None) -> dict[str, Any]:
        sx, sy = rotate_around_center_cw(x, y, self.rotation)
        sr = (r + self.rotation) % 4
        e = _make_building_entry(t, sx, sy, l, sr, c)
        self.entries.append(e)
        return e

    def to_island_entry(self) -> dict[str, Any]:
        entry: dict[str, Any] = {"T": self.island_id}
        if self.x != 0:
            entry["X"] = self.x
        if self.y != 0:
            entry["Y"] = self.y
        if self.z != 0:
            entry["Z"] = self.z
        if self.rotation != 0:
            entry["R"] = self.rotation
        if self.extra_s is not None:
            entry["S"] = self.extra_s
        if self.entries:
            entry["B"] = {
                "$type": "Building",
                "Icon": {"Data": [None, None, None, None]},
                "Entries": self.entries,
                "BinaryVersion": self.version,
            }
        return entry


class IslandBuilder:
    def __init__(self, version: int = DEFAULT_VERSION, icon: list[str | None] | None = None):
        self.version = version
        self.icon = icon or [None, None, None, None]
        self.platforms: list[PlatformBuilder] = []

    def platform(self, island_id: str, x: int = 0, y: int = 0, z: int = 0, rotation: int | str = 0, extra_s: str | None = None) -> PlatformBuilder:
        p = PlatformBuilder(island_id, x=x, y=y, z=z, rotation=rotation, extra_s=extra_s, version=self.version)
        self.platforms.append(p)
        return p

    def to_dict(self) -> dict[str, Any]:
        bp: dict[str, Any] = {
            "$type": "Island",
            "Icon": {"Data": self.icon},
            "Entries": [p.to_island_entry() for p in self.platforms],
            "BinaryVersion": self.version,
        }
        return {"V": self.version, "BP": bp}

    def validate(self, version: int | None = None) -> dict[str, Any]:
        return validate_blueprint(self.to_dict(), target_version=version or self.version)

    def encode(self, version: int | None = None) -> str:
        return encode(self.to_dict(), version=version or self.version)

    def save(self, path: str | Path, version: int | None = None) -> str:
        return save_blueprint(self.to_dict(), path, version=version or self.version)


# ---------------------------------------------------------------------------
# Recipe JSON Builder
# ---------------------------------------------------------------------------

def _apply_recipe_items(target: _BasePlacementMixin, items: list[dict[str, Any]], offset: tuple[int, int, int] = (0, 0, 0)) -> None:
    ox, oy, ol = offset
    for item in items:
        op = item.get("op", "place")
        if op == "place":
            btype = item["type"]
            at = item["at"]
            x, y = int(at[0]) + ox, int(at[1]) + oy
            l = (int(at[2]) if len(at) > 2 else int(item.get("l", 0))) + ol
            d = item.get("direction", item.get("r", 0))
            cfg = item.get("config")
            if cfg is None:
                if "text" in item:
                    cfg = encode_label(str(item["text"]))
                elif "signal" in item:
                    sig = item["signal"]
                    if isinstance(sig, dict):
                        cfg = encode_constant_signal(
                            sig.get("value"),
                            kind=sig.get("kind"),
                            shape=sig.get("shape"),
                            fluid=sig.get("fluid"),
                        )
                    else:
                        cfg = encode_constant_signal(sig)
                elif "shape" in item:
                    cfg = encode_item_producer(item["shape"])
                elif "fluid" in item:
                    cfg = encode_fluid_producer(item["fluid"])
                elif "pressed" in item:
                    cfg = encode_button(bool(item["pressed"]))
                elif "compare_mode" in item:
                    cfg = encode_compare_gate(item["compare_mode"])
            target.place(btype, x, y, l=l, direction=d, config=cfg)
        elif op == "line":
            s = item["from"]
            e = item["to"]
            l = int(item.get("l", 0)) + ol
            target.line(
                item["type"],
                (int(s[0]) + ox, int(s[1]) + oy),
                (int(e[0]) + ox, int(e[1]) + oy),
                l=l,
                direction=item.get("direction"),
            )
        elif op == "belt_path":
            pts = [(int(p[0]) + ox, int(p[1]) + oy) for p in item["points"]]
            l = int(item.get("l", 0)) + ol
            target.belt_path(pts, l=l)
        elif op == "repeat":
            count = int(item["count"])
            step = item["offset"]
            sx, sy = int(step[0]), int(step[1])
            sl = int(step[2]) if len(step) > 2 else 0
            for i in range(count):
                _apply_recipe_items(target, item["items"], offset=(ox + sx * i, oy + sy * i, ol + sl * i))
        else:
            raise ValueError(f"Unknown recipe op: {op!r}")


def build_from_recipe(recipe: dict[str, Any], version_override: int | None = None) -> dict[str, Any]:
    version = version_override or int(recipe.get("version", DEFAULT_VERSION))
    rtype = recipe.get("type", "island").lower()
    icon = recipe.get("icon")
    if rtype == "building":
        bb = BuildingBuilder(version=version, icon=icon)
        _apply_recipe_items(bb, recipe.get("buildings", []))
        return bb.to_dict()
    ib = IslandBuilder(version=version, icon=icon)
    for pspec in recipe.get("platforms", []):
        at = pspec.get("at", [0, 0])
        px, py = int(at[0]), int(at[1])
        pz = int(at[2]) if len(at) > 2 else int(pspec.get("z", 0))
        rot = pspec.get("rotation", pspec.get("r", 0))
        extra_s = pspec.get("s")
        if extra_s is None and "rail_colors" in pspec:
            extra_s = encode_rail_colors(pspec["rail_colors"])
        elif extra_s is None and "disabled_lanes" in pspec:
            extra_s = encode_disabled_lanes(pspec["disabled_lanes"])
        plat = ib.platform(pspec["id"], x=px, y=py, z=pz, rotation=rot, extra_s=extra_s)
        _apply_recipe_items(plat, pspec.get("buildings", []))
    return ib.to_dict()


# ---------------------------------------------------------------------------
# Validation Engine
# ---------------------------------------------------------------------------

def _validate_building_entries(
    entries: list[dict[str, Any]],
    cat: Catalog,
    errors: list[dict[str, Any]],
    warnings: list[dict[str, Any]],
    *,
    platform_idx: int | None = None,
    allowed_area: set[tuple[int, int]] | None = None,
    target_version: int = DEFAULT_VERSION,
) -> None:
    occupied: dict[tuple[int, int, int], int] = {}
    belts: dict[tuple[int, int, int], int] = {}

    for idx, e in enumerate(entries):
        t = e.get("T")
        x = int(e.get("X", 0))
        y = int(e.get("Y", 0))
        l = int(e.get("L", 0))
        r = int(e.get("R", 0))
        if r not in (0, 1, 2, 3):
            errors.append({"code": "INVALID_ROTATION", "platform": platform_idx, "entry": idx, "rotation": r})
            continue
        if not t or (cat.internal_variants and t not in cat.internal_variants):
            errors.append({"code": "UNKNOWN_BUILDING", "platform": platform_idx, "entry": idx, "type": t})
        if error := layer_violation(t, l):
            errors.append({**error, "platform": platform_idx, "entry": idx, "pos": [x, y, l]})
        if target_version <= 1122 and t in V1137_ONLY_BUILDINGS:
            errors.append({"code": "V1122_INCOMPATIBLE_BUILDING", "platform": platform_idx, "entry": idx, "type": t})
        if target_version <= 1122 and t == "ConstantSignalDefaultInternalVariant" and "C" in e:
            sig = decode_constant_signal(e["C"])
            if sig.get("kind") == "fluid" and sig.get("fluid") not in VALID_FLUID_COLORS_V1122:
                errors.append({"code": "V1122_INCOMPATIBLE_FLUID_COLOR", "platform": platform_idx, "entry": idx, "color": sig.get("fluid")})

        tiles = cat.building_tiles(t, x, y, l, r)
        for tx, ty, tz in tiles:
            pos = (tx, ty, tz)
            if pos in occupied:
                errors.append({
                    "code": "BUILDING_OVERLAP",
                    "platform": platform_idx,
                    "entry": idx,
                    "conflicts_with": occupied[pos],
                    "position": [tx, ty, tz],
                })
            else:
                occupied[pos] = idx
            if allowed_area is not None and (tx, ty) not in allowed_area:
                errors.append({
                    "code": "OUT_OF_BUILD_AREA",
                    "platform": platform_idx,
                    "entry": idx,
                    "position": [tx, ty, tz],
                })
            if tz < 0 or tz >= ISLAND_SIZE:
                errors.append({
                    "code": "INVALID_LAYER",
                    "platform": platform_idx,
                    "entry": idx,
                    "position": [tx, ty, tz],
                })

        if t == "BeltDefaultForwardInternalVariant":
            belts[(x, y, l)] = r

    for (bx, by, bl), br in belts.items():
        dx, dy = DIR_VEC[br]
        nxt = (bx + dx, by + dy, bl)
        if nxt in belts and (belts[nxt] + 2) % 4 == br:
            warnings.append({
                "code": "BELT_DIRECTION_MISMATCH",
                "platform": platform_idx,
                "position": [nxt[0], nxt[1], nxt[2]],
                "expected": DIR_NAME[br],
                "actual": DIR_NAME[belts[nxt]],
            })


def validate_blueprint(root: dict[str, Any], target_version: int | None = None) -> dict[str, Any]:
    cat = get_catalog()
    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []

    v = target_version or int(root.get("V", DEFAULT_VERSION))
    bp = root.get("BP", root)
    btype = bp.get("$type")
    entries = bp.get("Entries")

    if btype not in ("Island", "Building"):
        errors.append({"code": "INVALID_BLUEPRINT_TYPE", "type": btype})
    if not isinstance(entries, list) or len(entries) == 0:
        errors.append({"code": "EMPTY_ENTRIES"})
    else:
        if btype == "Building":
            _validate_building_entries(entries, cat, errors, warnings, target_version=v)
        elif btype == "Island":
            occupied_chunks: dict[tuple[int, int, int], int] = {}
            for pidx, p in enumerate(entries):
                it = p.get("T")
                px, py, pz = int(p.get("X", 0)), int(p.get("Y", 0)), int(p.get("Z", 0))
                pr = int(p.get("R", 0))
                if pr not in (0, 1, 2, 3):
                    errors.append({"code": "INVALID_ISLAND_ROTATION", "platform": pidx, "rotation": pr})
                    continue
                if not it or (cat.islands and it not in cat.islands):
                    errors.append({"code": "UNKNOWN_ISLAND", "platform": pidx, "type": it})
                if v <= 1122 and it in V1137_ONLY_ISLANDS:
                    errors.append({"code": "V1122_INCOMPATIBLE_ISLAND", "platform": pidx, "type": it})

                info = cat.island(it)
                if info:
                    for tx, ty, tz in info.get("tiles", [[0, 0, 0]]):
                        rx, ry = rotate_offset_cw(tx, ty, pr)
                        cpos = (px + rx, py + ry, pz + tz)
                        if cpos in occupied_chunks:
                            errors.append({
                                "code": "ISLAND_OVERLAP",
                                "platform": pidx,
                                "conflicts_with": occupied_chunks[cpos],
                                "chunk": list(cpos),
                            })
                        else:
                            occupied_chunks[cpos] = pidx

                nested = p.get("B")
                if nested is not None:
                    if nested.get("$type") != "Building":
                        errors.append({"code": "INVALID_NESTED_TYPE", "platform": pidx})
                    else:
                        allowed = cat.island_build_area_set(it, pr) if info else None
                        _validate_building_entries(
                            nested.get("Entries", []),
                            cat,
                            errors,
                            warnings,
                            platform_idx=pidx,
                            allowed_area=allowed if allowed else None,
                            target_version=v,
                        )

    valid = len(errors) == 0
    status = "CONNECTIVITY_CHECKED" if valid else "INVALID"
    return {
        "valid": valid,
        "status": status,
        "version": v,
        "errors": errors,
        "warnings": warnings,
        "summary": inspect_blueprint(root),
    }


# ---------------------------------------------------------------------------
# SVG Preview (Pure Stdlib)
# ---------------------------------------------------------------------------

CATEGORY_COLORS = {
    "belts": "#4A90E2",
    "pipes": "#9B59B6",
    "wires": "#E67E22",
    "processing": "#2ECC71",
    "extraction": "#1ABC9C",
    "simulated": "#95A5A6",
    "creative": "#F1C40F",
    "other": "#7F8C8D",
}


def preview_svg(root: dict[str, Any], layer: int | None = None, cell_size: int = 24) -> str:
    cat = get_catalog()
    bp = root.get("BP", root)
    btype = bp.get("$type")

    rects: list[str] = []
    overlays: list[str] = []
    min_x, min_y, max_x, max_y = 0, 0, 20, 20

    def draw_buildings(entries: list[dict[str, Any]], ox: int, oy: int) -> None:
        nonlocal min_x, min_y, max_x, max_y
        for e in entries:
            l = int(e.get("L", 0))
            if layer is not None and l != layer:
                continue
            t = e.get("T", "")
            x = int(e.get("X", 0)) + ox
            y = int(e.get("Y", 0)) + oy
            r = int(e.get("R", 0))
            info = cat.building(t)
            variant_id = info.get("variant") if info else None
            category = cat.variants.get(variant_id, {}).get("category", "other") if variant_id else "other"
            color = CATEGORY_COLORS.get(category, "#7F8C8D")
            opacity = 0.85 if l == 0 else max(0.45, 0.85 - 0.15 * l)
            tiles = cat.building_tiles(t, x, y, l, r)
            for tx, ty, _ in tiles:
                min_x, min_y = min(min_x, tx), min(min_y, ty)
                max_x, max_y = max(max_x, tx + 1), max(max_y, ty + 1)
                rects.append(
                    f'<rect x="{tx * cell_size + 1}" y="{ty * cell_size + 1}" '
                    f'width="{cell_size - 2}" height="{cell_size - 2}" rx="3" '
                    f'fill="{color}" fill-opacity="{opacity:.2f}" stroke="#1f2937" stroke-width="0.8"/>'
                )
            cx = (x + 0.5) * cell_size
            cy = (y + 0.5) * cell_size
            dx, dy = DIR_VEC[r % 4]
            x2 = cx + dx * cell_size * 0.32
            y2 = cy + dy * cell_size * 0.32
            overlays.append(
                f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                f'stroke="#ffffff" stroke-width="2" stroke-linecap="round"/>'
            )
            if t == "LabelDefaultInternalVariant" and "C" in e:
                txt = html.escape(decode_label(e["C"]))
                overlays.append(
                    f'<text x="{cx:.1f}" y="{cy - 4:.1f}" font-size="10" fill="#111827" '
                    f'text-anchor="middle" font-family="monospace">{txt}</text>'
                )

    if btype == "Island":
        for p in bp.get("Entries", []):
            it = p.get("T", "")
            px, py = int(p.get("X", 0)) * ISLAND_SIZE, int(p.get("Y", 0)) * ISLAND_SIZE
            pr = int(p.get("R", 0))
            area = cat.island_build_area_set(it, pr)
            for ax, ay in area:
                gx, gy = px + ax, py + ay
                min_x, min_y = min(min_x, gx), min(min_y, gy)
                max_x, max_y = max(max_x, gx + 1), max(max_y, gy + 1)
                rects.append(
                    f'<rect x="{gx * cell_size}" y="{gy * cell_size}" '
                    f'width="{cell_size}" height="{cell_size}" fill="#e5e7eb" stroke="#d1d5db" stroke-width="0.5"/>'
                )
            nested = p.get("B")
            if isinstance(nested, dict):
                draw_buildings(nested.get("Entries", []), px, py)
    else:
        draw_buildings(bp.get("Entries", []), 0, 0)

    pad = cell_size
    vx = min_x * cell_size - pad
    vy = min_y * cell_size - pad
    vw = max(1, (max_x - min_x) * cell_size + 2 * pad)
    vh = max(1, (max_y - min_y) * cell_size + 2 * pad)

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vx} {vy} {vw} {vh}" '
        f'width="{vw}" height="{vh}" style="background:#f9fafb">\n'
        + "\n".join(rects)
        + "\n"
        + "\n".join(overlays)
        + "\n</svg>\n"
    )


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="shapez2_bp", description="Shapez 2 Blueprint Runtime CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_b = sub.add_parser("buildings", help="List or search buildings")
    p_b.add_argument("--search", "-s", default="")
    p_b.add_argument("--json", action="store_true")

    p_i = sub.add_parser("islands", help="List or search islands")
    p_i.add_argument("--search", "-s", default="")
    p_i.add_argument("--json", action="store_true")

    p_ins = sub.add_parser("inspect", help="Inspect a blueprint file or code")
    p_ins.add_argument("input")
    p_ins.add_argument("--json", action="store_true")

    p_dec = sub.add_parser("decode", help="Decode blueprint to raw JSON")
    p_dec.add_argument("input")
    p_dec.add_argument("-o", "--output")

    p_enc = sub.add_parser("encode", help="Encode raw JSON to blueprint code")
    p_enc.add_argument("input")
    p_enc.add_argument("-o", "--output")
    p_enc.add_argument("--version", type=int, default=None)

    p_bld = sub.add_parser("build", help="Build blueprint from Recipe JSON")
    p_bld.add_argument("recipe")
    p_bld.add_argument("-o", "--output")
    p_bld.add_argument("--version", type=int, default=None)
    p_bld.add_argument("--preview", help="Optional SVG preview output path")
    p_bld.add_argument("--json", action="store_true")

    p_val = sub.add_parser("validate", help="Validate blueprint file or code")
    p_val.add_argument("input")
    p_val.add_argument("--version", type=int, default=None)
    p_val.add_argument("--json", action="store_true")

    p_pre = sub.add_parser("preview", help="Generate SVG preview")
    p_pre.add_argument("input")
    p_pre.add_argument("-o", "--output", required=True)
    p_pre.add_argument("--layer", type=int, default=None)

    args = parser.parse_args(argv)
    cat = get_catalog()

    if args.cmd == "buildings":
        items = cat.search_buildings(args.search) if args.search else [{"id": k, **v} for k, v in cat.internal_variants.items()]
        if args.json:
            print(json.dumps(items, ensure_ascii=False, indent=2))
        else:
            for it in items:
                print(f"{it['id']}\t{it.get('title','')}\t{it.get('size')}")
        return 0

    if args.cmd == "islands":
        items = cat.search_islands(args.search) if args.search else [{"id": k, **v} for k, v in cat.islands.items()]
        if args.json:
            print(json.dumps(items, ensure_ascii=False, indent=2))
        else:
            for it in items:
                print(f"{it['id']}\t{it.get('title','')}\tcost={it.get('unitCost')}")
        return 0

    if args.cmd == "inspect":
        root = load_blueprint(args.input)
        info = inspect_blueprint(root)
        print(json.dumps(info, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "decode":
        root = load_blueprint(args.input)
        root.pop("_major", None)
        out = json.dumps(root, ensure_ascii=False, indent=2)
        if args.output:
            Path(args.output).write_text(out, encoding="utf-8")
        else:
            print(out)
        return 0

    if args.cmd == "encode":
        raw = json.loads(Path(args.input).read_text(encoding="utf-8"))
        code = encode(raw, version=args.version)
        if args.output:
            Path(args.output).write_text(code, encoding="utf-8")
        else:
            print(code)
        return 0

    if args.cmd == "build":
        recipe = json.loads(Path(args.recipe).read_text(encoding="utf-8"))
        root = build_from_recipe(recipe, version_override=args.version)
        report = validate_blueprint(root, target_version=args.version or root.get("V"))
        if not report["valid"]:
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 1
        code = encode(root, version=args.version or root.get("V"))
        if args.output:
            Path(args.output).write_text(code, encoding="utf-8")
        if args.preview:
            Path(args.preview).write_text(preview_svg(root), encoding="utf-8")
        if args.json:
            print(json.dumps({"valid": True, "code": code, "report": report}, ensure_ascii=False, indent=2))
        else:
            print(code)
        return 0

    if args.cmd == "validate":
        root = load_blueprint(args.input)
        report = validate_blueprint(root, target_version=args.version)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["valid"] else 1

    if args.cmd == "preview":
        root = load_blueprint(args.input)
        Path(args.output).write_text(preview_svg(root, layer=args.layer), encoding="utf-8")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
