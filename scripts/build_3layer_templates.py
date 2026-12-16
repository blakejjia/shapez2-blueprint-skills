#!/usr/bin/env python3
"""Generate the basic 3-layer (L=0/1/2) Shapez 2 blueprint pack directly into
the user's game blueprint library.

Default destination (Windows, portable across user accounts):
    %USERPROFILE%\\AppData\\LocalLow\\tobspr Games\\shapez 2\\blueprints

The generated files are placed in the same folders / naming style as the
user's existing library (常规 and 常规\\其他). The skill repository itself
stores only the generator and reference metadata, never generated blueprints.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import shapez2_bp as bp  # noqa: E402

DATA = ROOT / "references" / "data"

def default_library_dir() -> Path:
    """Portable Windows blueprint library path (no hardcoded username)."""
    home = Path(os.environ.get("USERPROFILE") or Path.home())
    return home / "AppData" / "LocalLow" / "tobspr Games" / "shapez 2" / "blueprints"


def _apply(platform, entries, layer: int, *, replace_t=None):
    for e in entries:
        t = e["T"]
        if replace_t and t in replace_t:
            t = replace_t[t]
        platform.place(t, e["X"], e["Y"], l=layer, direction=e["R"], config=e.get("C"))


def _new_platform():
    ib = bp.IslandBuilder(version=1137)
    p = ib.platform("Foundation_1x1", x=0, y=0, z=0, rotation=0)
    return ib, p


_PATTERNS = json.loads((DATA / "3layer_patterns.json").read_text(encoding="utf-8"))
_ROT_PATTERN = _PATTERNS["rotate_cw90_single_floor"]
_PIN_PATTERN = _PATTERNS["pin_pusher_single_floor"]


def build_rotation(variant: str):
    ib, p = _new_platform()
    rep = {
        "cw": {},
        "ccw": {"RotatorOneQuadInternalVariant": "RotatorOneQuadCCWInternalVariant"},
        "180": {"RotatorOneQuadInternalVariant": "RotatorHalfInternalVariant"},
    }[variant]
    for L in (0, 1, 2):
        _apply(p, _ROT_PATTERN, L, replace_t=rep)
    return ib


def build_lift(lift_type: str, in_layer: int, out_layer: int):
    ib, p = _new_platform()
    for y in range(8, 12):
        p.place("BeltPortReceiverInternalVariant", 2, y, l=in_layer, direction=0)
        for x in range(3, 9):
            p.place("BeltDefaultForwardInternalVariant", x, y, l=in_layer, direction=0)
        p.place(lift_type, 9, y, l=in_layer, direction=0)
        for x in range(10, 17):
            p.place("BeltDefaultForwardInternalVariant", x, y, l=out_layer, direction=0)
        p.place("BeltPortSenderInternalVariant", 17, y, l=out_layer, direction=0)
    return ib


def _place_belt_path(platform, cells, layer, flow_in):
    n = len(cells)
    def vec_dir(dx, dy):
        return { (1, 0): 0, (0, 1): 1, (-1, 0): 2, (0, -1): 3 }[(dx, dy)]
    for i, (x, y) in enumerate(cells):
        din = flow_in if i == 0 else vec_dir(x - cells[i-1][0], y - cells[i-1][1])
        dout = vec_dir(cells[i+1][0] - x, cells[i+1][1] - y) if i < n - 1 else 3
        if din == dout:
            platform.place("BeltDefaultForwardInternalVariant", x, y, l=layer, direction=dout)
        elif (din - 1) % 4 == dout:
            platform.place("BeltDefaultLeftInternalVariant", x, y, l=layer, direction=din)
        elif (din + 1) % 4 == dout:
            platform.place("BeltDefaultLeftInternalVariantMirrored", x, y, l=layer, direction=din)
        else:
            raise ValueError(f"invalid belt turn at {(x, y)}: {din} -> {dout}")


def build_stacker():
    """1??? (1-layer full interface): Foundation_1x2, 24 straight stackers (ratio 6).
    Left input = 4 belts on L0 (bottom stream), right input = 4 belts on L1 (top stream),
    top output = 4 belts on L0. Internal output routing uses L2 lifts for clean full-speed routing."""
    STACK_X = [9, 12, 27, 30]
    TRUNK_X = [8, 11, 26, 29]
    OUT_X = [10, 13, 28, 31]
    OUT_PORTS = [10, 11, 28, 29]
    ROWS = range(7, 13)
    ib = bp.IslandBuilder(version=1137)
    p = ib.platform("Foundation_1x2", x=0, y=0, z=0, rotation=0)
    for xs in STACK_X:
        for y in ROWS:
            p.place("StackerStraightInternalVariant", xs, y, l=0, direction=0)
    for xt in TRUNK_X:
        for L in (0, 1):
            for y in (8, 9, 10, 11, 12):
                p.place("Splitter1To2LInternalVariantMirrored", xt, y, l=L, direction=3)
            p.place("BeltDefaultLeftInternalVariantMirrored", xt, 7, l=L, direction=3)
    for xo in OUT_X:
        p.place("BeltDefaultLeftInternalVariant", xo, 12, l=0, direction=0)
        for y in range(7, 12):
            p.place("Merger2To1LInternalVariant", xo, y, l=0, direction=3)
        p.place("Lift2UpForwardInternalVariant", xo, 6, l=0, direction=3)
    for i, y in enumerate(range(8, 12)):
        p.place("BeltPortReceiverInternalVariant", 2, y, l=0, direction=0)
        p.place("BeltPortReceiverInternalVariant", 37, y, l=1, direction=2)
        p.place("BeltPortSenderInternalVariant", OUT_PORTS[i], 2, l=0, direction=3)
    for px in OUT_PORTS:
        p.place("Lift2DownForwardInternalVariant", px, 3, l=2, direction=3)
    routes = json.loads((DATA / "1layer_stack_routes.json").read_text(encoding="utf-8"))
    for cells in routes["l0_inputs"]:
        _place_belt_path(p, cells, 0, 0)
    for cells in routes["l1_inputs"]:
        _place_belt_path(p, cells, 1, 2)
    for cells in routes["l2_outputs"]:
        _place_belt_path(p, cells, 2, 3)
    return ib


def build_stacker2():
    """2??? (2-layer full interface): Foundation_2x4, 48 straight stackers (ratio 6).
    Left input = 2? = 8 belts on L0 (bottom stream), right input = 2? = 8 belts on L1 (top stream),
    top output = 2? = 8 belts on L0 on the long north side. Internal output routing uses L2 lifts."""
    STACK_X = [-10, -2, 6, 14, 22, 30, 38, 46]
    TRUNK_X = [x - 1 for x in STACK_X]
    OUT_X = [x + 1 for x in STACK_X]
    OUT_PORTS = [8, 9, 10, 11, 28, 29, 30, 31]
    Y0 = 14
    ROWS = range(Y0, Y0 + 6)
    ib = bp.IslandBuilder(version=1137)
    p = ib.platform("Foundation_2x4", x=0, y=0, z=0, rotation=0)
    for xs in STACK_X:
        for y in ROWS:
            p.place("StackerStraightInternalVariant", xs, y, l=0, direction=0)
    for xt in TRUNK_X:
        for L in (0, 1):
            for y in range(Y0 + 1, Y0 + 6):
                p.place("Splitter1To2LInternalVariantMirrored", xt, y, l=L, direction=3)
            p.place("BeltDefaultLeftInternalVariantMirrored", xt, Y0, l=L, direction=3)
    for xo in OUT_X:
        p.place("BeltDefaultLeftInternalVariant", xo, Y0 + 5, l=0, direction=0)
        for y in range(Y0, Y0 + 5):
            p.place("Merger2To1LInternalVariant", xo, y, l=0, direction=3)
        p.place("Lift2UpForwardInternalVariant", xo, Y0 - 1, l=0, direction=3)
    port_rows = list(range(8, 12)) + list(range(28, 32))
    for y in port_rows:
        p.place("BeltPortReceiverInternalVariant", -18, y, l=0, direction=0)
        p.place("BeltPortReceiverInternalVariant", 57, y, l=1, direction=2)
    for px in OUT_PORTS:
        p.place("BeltPortSenderInternalVariant", px, 2, l=0, direction=3)
        p.place("Lift2DownForwardInternalVariant", px, 3, l=2, direction=3)
    routes = json.loads((DATA / "2layer_stack_routes.json").read_text(encoding="utf-8"))
    for cells in routes["l0_inputs"]:
        _place_belt_path(p, cells, 0, 0)
    for cells in routes["l1_inputs"]:
        _place_belt_path(p, cells, 1, 2)
    for cells in routes["l2_outputs"]:
        _place_belt_path(p, cells, 2, 3)
    return ib


def build_cutter():
    ib, p = _new_platform()
    for L in (0, 1, 2):
        for y in (9, 11):
            p.place("BeltPortReceiverInternalVariant", 2, y, l=L, direction=0)
            for x in range(3, 10):
                p.place("BeltDefaultForwardInternalVariant", x, y, l=L, direction=0)
            p.place("CutterDefaultInternalVariant", 10, y, l=L, direction=0)
        for y in range(8, 12):
            for x in range(11, 17):
                p.place("BeltDefaultForwardInternalVariant", x, y, l=L, direction=0)
            p.place("BeltPortSenderInternalVariant", 17, y, l=L, direction=0)
    return ib


def build_painter():
    ib, p = _new_platform()
    for L in (0, 1, 2):
        p.place("BeltPortReceiverInternalVariant", 2, 8, l=L, direction=0)
        for x in range(3, 10):
            p.place("BeltDefaultForwardInternalVariant", x, 8, l=L, direction=0)
        p.place("PainterDefaultInternalVariant", 10, 8, l=L, direction=0)
        for x in range(11, 17):
            p.place("BeltDefaultForwardInternalVariant", x, 8, l=L, direction=0)
        p.place("BeltPortSenderInternalVariant", 17, 8, l=L, direction=0)
        p.place("FluidPortReceiverInternalVariant", 2, 10, l=L, direction=0)
        for x in range(3, 10):
            p.place("PipeForwardInternalVariant", x, 10, l=L, direction=0)
        p.place("PipeJunctionInternalVariant", 10, 10, l=L, direction=3)
    return ib


def build_pin():
    ib, p = _new_platform()
    for L in (0, 1, 2):
        _apply(p, _PIN_PATTERN, L)
    return ib


def build_swapper():
    ib, p = _new_platform()
    for L in (0, 1, 2):
        for y in range(8, 12):
            p.place("BeltPortReceiverInternalVariant", 2, y, l=L, direction=0)
            for x in range(3, 10):
                p.place("BeltDefaultForwardInternalVariant", x, y, l=L, direction=0)
            for x in range(11, 17):
                p.place("BeltDefaultForwardInternalVariant", x, y, l=L, direction=0)
            p.place("BeltPortSenderInternalVariant", 17, y, l=L, direction=0)
        p.place("HalvesSwapperDefaultInternalVariant", 10, 9, l=L, direction=0)
        p.place("HalvesSwapperDefaultInternalVariant", 10, 11, l=L, direction=0)
    return ib


def build_mixer():
    ib, p = _new_platform()
    for L in (0, 1, 2):
        p.place("FluidPortReceiverInternalVariant", 2, 8, l=L, direction=0)
        p.place("FluidPortReceiverInternalVariant", 2, 9, l=L, direction=0)
        for x in range(3, 9):
            p.place("PipeForwardInternalVariant", x, 8, l=L, direction=0)
            p.place("PipeForwardInternalVariant", x, 9, l=L, direction=0)
        p.place("MixerDefaultInternalVariant", 9, 9, l=L, direction=0)
        for x in range(12, 17):
            p.place("PipeForwardInternalVariant", x, 9, l=L, direction=0)
        p.place("FluidPortSenderInternalVariant", 17, 9, l=L, direction=0)
    return ib


def build_trash():
    ib, p = _new_platform()
    for L in (0, 1, 2):
        for y in range(8, 12):
            p.place("BeltPortReceiverInternalVariant", 2, y, l=L, direction=0)
            sink = 4 + 2 * L
            for x in range(3, sink - int(L > 0)):
                p.place("BeltDefaultForwardInternalVariant", x, y, l=L, direction=0)
            if L:
                p.place(f"Lift{L}DownForwardInternalVariant", sink - 1, y, l=L)
            p.place("TrashDefaultInternalVariant", sink, y, l=0)
    return ib


# (id, relative path inside game blueprints folder, title, builder, description)
TEMPLATES = [
    ("01", "常规/3层顺转.spz2bp", "顺转90度 (顺时针) / Rotate CW 90", lambda: build_rotation("cw"),
     "1x1, 3层相同; 每层4通道 西进东出(共12进12出); 每层8个旋转器"),
    ("02", "常规/3层逆转.spz2bp", "逆转90度 (逆时针) / Rotate CCW 90", lambda: build_rotation("ccw"),
     "1x1, 3层相同; 每层4通道 西进东出; 每层8个反向旋转器"),
    ("03", "常规/3层转180.spz2bp", "旋转180度 / Rotate 180", lambda: build_rotation("180"),
     "1x1, 3层相同; 每层4通道 西进东出; 每层8个180度旋转器"),
    ("04", "常规/其他/层级转变 1_to_3.spz2bp", "升层 1层->3层 (L0->L2) / Lift2Up", lambda: build_lift("Lift2UpForwardInternalVariant", 0, 2),
     "1x1; 4通道 西(L0)进 -> 东(L2)出"),
    ("05", "常规/其他/层级转变 3_to_1.spz2bp", "降层 3层->1层 (L2->L0) / Lift2Down", lambda: build_lift("Lift2DownForwardInternalVariant", 2, 0),
     "1x1; 4通道 西(L2)进 -> 东(L0)出"),
    ("06a", "常规/其他/层级转变 1_to_2.spz2bp", "升层 1层->2层 (L0->L1) / Lift1Up", lambda: build_lift("Lift1UpForwardInternalVariant", 0, 1),
     "已存在同名游戏蓝图(条目一致), 默认不覆盖; --force 可重写"),
    ("06b", "常规/其他/层级转变 2_to_3.spz2bp", "升层 2层->3层 (L1->L2) / Lift1Up", lambda: build_lift("Lift1UpForwardInternalVariant", 1, 2),
     "1x1; 4通道 西(L1)进 -> 东(L2)出"),
    ("07a", "常规/其他/层级转变 2_to_1.spz2bp", "降层 2层->1层 (L1->L0) / Lift1Down", lambda: build_lift("Lift1DownForwardInternalVariant", 1, 0),
     "已存在同功能游戏蓝图(结构等价), 默认不覆盖; --force 可重写"),
    ("07b", "常规/其他/层级转变 3_to_2.spz2bp", "降层 3层->2层 (L2->L1) / Lift1Down", lambda: build_lift("Lift1DownForwardInternalVariant", 2, 1),
     "1x1; 4通道 西(L2)进 -> 东(L1)出"),
    ("08", "常规/1层堆叠.spz2bp", "1层堆叠 / Stacker 1-layer full-speed", build_stacker,
     "1x2; 左输入4条满带(L0底层) + 右输入4条满带(L1顶层) -> 顶部输出4条满带(L0); 24个直堆叠器(1:6满速); 内部用L2升降走输出"),
    ("09", "常规/3层左右分开.spz2bp", "切割 / Cutter 3层", build_cutter,
     "1x1, 3层相同; 每层2通道 西(y9,y11)进 -> 东(y8-11) 4通道出; 每层2个切割器"),
    ("10", "常规/3层染色.spz2bp", "染色 / Painter 3层", build_painter,
     "1x1, 3层相同; 每层 形状 西(y8)进->东(y8)出; 流体 西(y10)进; 每层1个染色器"),
    ("11", "常规/3层顶针.spz2bp", "顶针 / Pin Pusher 3层", build_pin,
     "1x1, 3层相同; 每层4通道 西进东出; 每层12个顶针(满带)"),
    ("12", "常规/3层左右交换.spz2bp", "左右交换 / Swapper 3层", build_swapper,
     "1x1, 3层相同; 每层4通道 西(y8-11)进 -> 东(y8-11)出; 每层2对交换器"),
    ("13", "常规/3层混色.spz2bp", "混色 / Color Mixer 3层", build_mixer,
     "1x1, 3层相同; 每层2流体 西(y8,y9)进 -> 1流体 东(y9)出; 每层1个混色器"),
    ("14", "常规/3层垃圾桶.spz2bp", "垃圾桶 / Trash 3层", build_trash,
     "1x1, 每层4通道 西(y8-11)进，上层降至 L0 销毁(无输出)"),
]


COVERS = {
    "01": ["icon:Number3", "icon:building.RotatorOneQuadVariant", "icon:RotateCW", None],
    "02": ["icon:Number3", "icon:building.RotatorOneQuadCCWVariant", "icon:RotateCCW", None],
    "03": ["icon:Number3", "icon:building.RotatorHalfVariant", None, None],
    "04": ["icon:Number3", "icon:building.Lift2LayerVariant", "icon:MoveLayerUp", None],
    "05": ["icon:Number3", "icon:building.Lift2LayerVariant", "icon:MoveLayerDown", None],
    "06a": ["icon:Number3", "icon:building.Lift1LayerVariant", "icon:MoveLayerUp", None],
    "06b": ["icon:Number3", "icon:building.Lift1LayerVariant", "icon:MoveLayerUp", None],
    "07a": ["icon:Number3", "icon:building.Lift1LayerVariant", "icon:MoveLayerDown", None],
    "07b": ["icon:Number3", "icon:building.Lift1LayerVariant", "icon:MoveLayerDown", None],
    "08": ["icon:Number1", "icon:building.StackerStraightVariant", None, None],
    "08b": ["icon:Number2", "icon:building.StackerStraightVariant", None, None],
    "09": ["icon:Number3", "icon:building.CutterDefaultVariant", None, None],
    "10": ["icon:Number3", "icon:building.PainterDefaultVariant", None, None],
    "11": ["icon:Number3", "icon:building.PinPusherDefaultVariant", None, None],
    "12": ["icon:Number3", "icon:building.HalvesSwapperDefaultVariant", None, None],
    "13": ["icon:Number3", "icon:building.MixerDefaultVariant", None, None],
    "14": ["icon:Number3", "icon:building.TrashDefaultVariant", None, None],
}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Build the 3-layer basic Shapez 2 template pack")
    ap.add_argument("--out", type=Path, default=None, help="blueprint library root (default: %%USERPROFILE%%\\AppData\\LocalLow\\tobspr Games\\shapez 2\\blueprints)")
    ap.add_argument("--force", action="store_true", help="overwrite existing .spz2bp files")
    ap.add_argument("--icons-only", action="store_true", help="only update Icon cover on existing installed files (preserve buildings)")
    ap.add_argument("--preview-dir", type=Path, default=None, help="optional folder for SVG previews (not written to blueprint library)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    out_root = args.out or default_library_dir()
    print("blueprint library:", out_root)
    written = skipped = 0
    for tid, rel, title, builder, desc in TEMPLATES:
        target = out_root / rel
        exists = target.exists()
        icon = COVERS.get(tid, [None, None, None, None])
        if exists and args.icons_only:
            if args.dry_run:
                print(f"WOULD SET ICON {tid} {rel} {icon}")
                continue
            root = bp.decode(target.read_text(encoding="utf-8").strip(), strict=False)
            root["BP"]["Icon"] = {"Data": icon}
            rep = bp.validate_blueprint(root)
            if not rep["valid"]:
                raise SystemExit(f"{tid} INVALID after icon update: {rep['errors'][:5]}")
            target.write_text(bp.encode(root), encoding="utf-8")
            print(f"ICON {tid} {rel} {icon}")
            written += 1
            continue
        ib = builder()
        ib.icon = icon
        root = ib.to_dict()
        rep = bp.validate_blueprint(root)
        if not rep["valid"]:
            raise SystemExit(f"{tid} INVALID: {rep['errors'][:5]}")
        code = ib.encode()
        if exists and not args.force:
            print(f"SKIP {tid} {rel} (already exists; use --force to overwrite or --icons-only)")
            skipped += 1
            continue
        if args.dry_run:
            print(f"WOULD WRITE {tid} {rel} entries={rep['summary']['nested_building_count']}")
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(code, encoding="utf-8")
        if args.preview_dir is not None:
            args.preview_dir.mkdir(parents=True, exist_ok=True)
            svg_name = Path(rel).stem.replace(" ", "_") + ".svg"
            (args.preview_dir / svg_name).write_text(bp.preview_svg(root), encoding="utf-8")
        print(f"OK {tid} {rel} entries={rep['summary']['nested_building_count']} warnings={len(rep['warnings'])}")
        written += 1
    print(f"done: written={written} skipped={skipped} -> {out_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
