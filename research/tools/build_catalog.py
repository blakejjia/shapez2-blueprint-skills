"""Generate the skill's standalone building/island catalog from game-derived data.

Sources:
  * shapez2 2.1.1 gameFiles/buildings.json + islands.json (extracted from game 1122)
  * English translations extracted from the installed game 1.1.0-rc2 resources.assets
    (research/gamedata_current/translations-en.json)
  * Shapez Vortex repo buildings.json for belt input/output port metadata
  * New 1.1 entries missing from the 1122 gameFiles, with footprints inferred from
    the V1137 blueprint corpus (see research/local_blueprints + research/vortex).

Outputs:
  references/data/buildings.json
  references/data/islands.json
  references/buildings.md
  references/islands.md
"""

from __future__ import annotations

import json
from pathlib import Path

from shapez2 import buildings, islands

ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "references"
DATA = REF / "data"
TRANS_PATH = ROOT / "research" / "gamedata_current" / "translations-en.json"
VORTEX_BUILDINGS = ROOT / "research" / "vortex" / "repo_buildings.json"

CATEGORIES: dict[str, list[str]] = {
    "belts": [
        "BeltDefaultVariant", "BeltFilterDefaultVariant", "BeltReaderDefaultVariant",
        "BeltPortSenderVariant", "BeltPortReceiverVariant",
        "Splitter1To2Variant", "Splitter1To3Variant", "SplitterTShapeVariant",
        "SplitterOverflowVariant",
        "Merger2To1Variant", "Merger3To1Variant", "MergerTShapeVariant",
        "Lift1LayerVariant", "Lift2LayerVariant",
    ],
    "pipes": [
        "PipeDefaultVariant", "Pipe1LayerVariant", "Pipe2LayerVariant",
        "PipeGateDefaultVariant", "PumpDefaultVariant",
        "FluidPortSenderVariant", "FluidPortReceiverVariant",
        "FluidStorageDefaultVariant",
    ],
    "wires": [
        "WireDefaultVariant", "WireBridgeVariant",
        "WireTransmitterSenderVariant", "WireTransmitterReceiverVariant",
        "WireGlobalTransmitterReceiverVariant",
        "ControlledSignalTransmitterVariant", "ControlledSignalReceiverVariant",
        "ConstantSignalDefaultVariant", "ButtonDefaultVariant", "LabelDefaultVariant",
        "DisplayDefaultVariant", "Display2x2Variant", "Display3x3Variant",
        "LogicGateAndVariant", "LogicGateOrVariant", "LogicGateNotVariant",
        "LogicGateXOrVariant", "LogicGateCompareVariant", "LogicGateIfVariant",
    ],
    "processing": [
        "RotatorOneQuadVariant", "RotatorOneQuadCCWVariant", "RotatorHalfVariant",
        "CutterDefaultVariant", "CutterHalfVariant",
        "StackerDefaultVariant", "StackerStraightVariant",
        "PainterDefaultVariant", "CrystalGeneratorDefaultVariant",
        "PinPusherDefaultVariant", "HalvesSwapperDefaultVariant",
        "MixerDefaultVariant", "TrashDefaultVariant",
    ],
    "extraction": ["ExtractorDefaultVariant"],
    "simulated": [
        "VirtualRotatorDefaultVariant", "VirtualRotatorCCWVariant",
        "VirtualHalfCutterDefaultVariant", "VirtualStackerDefaultVariant",
        "VirtualUnstackerDefaultVariant", "VirtualPainterDefaultVariant",
        "VirtualCrystalGeneratorDefaultVariant", "VirtualHalvesSwapperDefaultVariant",
        "VirtualPinPusherDefaultVariant", "VirtualAnalyzerDefaultVariant",
    ],
    "creative": [
        "SandboxItemProducerDefaultVariant", "SandboxFluidProducerDefaultVariant",
    ],
    "other": [],
}

# Correct the simulated variant IDs against the actual catalog after loading.
VARIANT_CATEGORY: dict[str, str] = {}
for cat, vids in CATEGORIES.items():
    for vid in vids:
        VARIANT_CATEGORY[vid] = cat

# New buildings added after the 1122 gameFiles, with footprints inferred from
# V1137 blueprints (validation of all corpus occurrences: zero overlaps, all
# inside platform build areas).
PATCHED_BUILDINGS: dict[str, dict] = {
    "Display2x2Variant": {
        "internal": {
            "Display2x2InternalVariant": [[0, 0, 0], [1, 0, 0], [0, -1, 0], [1, -1, 0]],
            "Display2x2InternalVariantMirrored": [[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0]],
        },
        "note": "2x2 display (new in 1.1); normal variant extends north of origin, mirrored extends south. Footprint inferred from V1137 corpus.",
    },
    "Display3x3Variant": {
        "internal": {
            "Display3x3InternalVariant": [[x, y, 0] for x in range(3) for y in (-2, -1, 0)],
            "Display3x3InternalVariantMirrored": [[x, y, 0] for x in range(3) for y in (0, 1, 2)],
        },
        "note": "3x3 display (new in 1.1); normal variant extends north of origin, mirrored extends south. Footprint inferred from V1137 corpus.",
    },
    "VirtualRotatorCCWVariant": {
        "internal": {"VirtualRotatorCCWInternalVariant": [[0, 0, 0]]},
        "note": "Simulated Reverse Rotator (CCW), new in 1.1; 1x1 tile. ID seen in V1137 corpus.",
    },
    "HubDefaultVariant": {
        "internal": {"HubDefaultInternalVariant": [[0, 0, 0]]},
        "note": "The Hub itself; not player-buildable, listed for completeness. Footprint is a placeholder.",
    },
}

# Extra per-internal-variant notes / behavior hints.
NOTES: dict[str, str] = {
    "BeltDefaultForwardInternalVariant": "R=0 points East (+X), R=1 South (+Y), R=2 West (-X), R=3 North (-Y).",
    "BeltDefaultLeftInternalVariant": "Curved belt, input from West (dir 2), output North (dir 3) at R=0 (turns left).",
    "BeltDefaultLeftInternalVariantMirrored": "Curved belt, input from West (dir 2), output South (dir 1) at R=0 (turns right).",
    "BeltPortSenderInternalVariant": "Belt Launcher: sends belt items to space belts (place on a notch edge).",
    "BeltPortReceiverInternalVariant": "Belt Catcher: receives belt items from space belts.",
    "FluidPortSenderInternalVariant": "Fluid Launcher.",
    "FluidPortReceiverInternalVariant": "Fluid Catcher.",
    "LabelDefaultInternalVariant": "C = int16 LE length + UTF-8 text (empty text = 00 00). Default text 'Label'.",
    "ConstantSignalDefaultInternalVariant": "C = signal type byte (+ payload); see references/format.md. Default = null (01).",
    "LogicGateCompareInternalVariant": "C = one byte mode 1 Equal, 2 >=, 3 >, 4 <, 5 <=, 6 !=.",
    "LogicGateCompareInternalVariantMirrored": "C = one byte mode 1 Equal, 2 >=, 3 >, 4 <, 5 <=, 6 !=.",
    "ControlledSignalReceiverInternalVariant": "Global Signal Receiver: C = 00 00 00 02 (omit for default).",
    "ControlledSignalReceiverInternalVariantMirrored": "Global Signal Receiver mirrored: C = 00 00 00 02 (omit for default).",
    "WireGlobalTransmitterReceiverInternalVariant": "Operator Signal Receiver: C = channel byte (00 or 01) + 00 00 02.",
    "ButtonDefaultInternalVariant": "C = 00 off / 01 on.",
    "SandboxItemProducerDefaultInternalVariant": "C = 00 empty, or 01 01 + int16 len + shape code.",
    "SandboxFluidProducerDefaultInternalVariant": "C = 00 empty, or 01 + color code char.",
    "ControlledSignalTransmitterInternalVariant": "Global Signal Transmitter (sender); no C needed.",
    "ControlledSignalTransmitterInternalVariantMirrored": "Global Signal Transmitter mirrored.",
    "Splitter1To2LInternalVariant": "1-to-2 splitter (left curve side), layer-aware. R=0 takes input from West and outputs East + side branch.",
    "Splitter1To2LInternalVariantMirrored": "Mirrored 1-to-2 splitter.",
    "Merger2To1LInternalVariant": "2-to-1 merger; R=0 output East, inputs West + side.",
    "Merger2To1LInternalVariantMirrored": "Mirrored 2-to-1 merger.",
    "RotatorOneQuadInternalVariant": "Rotates each shape quadrant 90 deg CW.",
    "RotatorOneQuadCCWInternalVariant": "Rotates each shape quadrant 90 deg CCW.",
    "RotatorHalfInternalVariant": "180 deg rotator.",
    "ExtractorDefaultInternalVariant": "Shape miner/extractor for a resource island.",
    "PainterDefaultInternalVariant": "3x2 footprint, 2 tiles (origin + south). Needs shape belt + fluid pipe + color.",
    "PainterDefaultInternalVariantMirrored": "Mirrored painter footprint extends north instead of south.",
    "CrystalGeneratorDefaultInternalVariant": "Grows crystals on shapes (2 tiles).",
    "MixerDefaultInternalVariant": "3x2 fluid mixer (mixes two colors + fluid).",
    "StackerStraightInternalVariant": "Stacker with straight output.",
    "StackerDefaultInternalVariant": "Bent stacker (outputs to the side).",
    "HalvesSwapperDefaultInternalVariant": "Swapper: swaps two opposing quadrants/halves.",
    "PinPusherDefaultInternalVariant": "Pushes a pin into the shape.",
    "TrashDefaultInternalVariant": "Trash: deletes shapes/fluids.",
    "WireDefaultForwardInternalVariant": "Wire Forward: R=0 East, 1 South, 2 West, 3 North.",
    "WireDefaultLeftInternalVariant": "Wire turn left (input West, output North at R=0).",
    "WireDefaultLeftInternalVariantMirrored": "Wire turn right (input West, output South at R=0).",
    "PipeForwardInternalVariant": "Pipe straight; R=0 East.",
    "PipeLeftInternalVariant": "Pipe turn left.",
    "PipeLeftInternalVariantMirrored": "Pipe turn right.",
}

ISLAND_NOTES: dict[str, str] = {
    "Foundation_1x1": "1 chunk; build area x2..17, y2..17 (main 14x14 at 3..16 plus 4 edge 4x1/1x4 notches).",
    "Foundation_1x1_Flipped": "Flipped (mirrored) 1x1 foundation; same footprint/build area.",
    "Foundation_1x2_Flipped": "Flipped 1x2 foundation.",
    "Layout_ShapeMiner": "Shape Miner: place an ExtractorDefaultInternalVariant on it (l 0).",
    "Layout_FluidMiner": "Fluid Miner: place a PumpDefaultInternalVariant on it.",
    "Layout_HUB": "The Hub platform (pre-placed in game; usually not part of blueprints).",
    "SpaceBelt_Forward": "Space belt straight node; islands in space. Names: SpaceBelt_<Layout>; R + T encode routing.",
    "SpacePipe_Forward": "Space pipe straight node; names: SpacePipe_<Layout>; R + T encode routing.",
    "Rail_Forward": "Rail node; S = connection count byte + 4-byte LE color bitmask per connection.",
    "Layout_TrainUnloader_Shapes": "S = int32 LE disabled lane count + lane indices (00 00 00 00 default).",
    "Layout_TrainUnloader_Shapes_Flipped": "S = int32 LE disabled lane count + lane indices.",
    "Layout_TrainUnloader_Fluids": "S = int32 LE disabled lane count + lane indices.",
    "Layout_TrainUnloader_Fluids_Flipped": "S = int32 LE disabled lane count + lane indices.",
    "Layout_TrainTransfer_Shape": "S = int32 LE disabled lane count + lane indices.",
    "Layout_TrainTransfer_Shape_Flipped": "S = int32 LE disabled lane count + lane indices.",
    "Layout_TrainTransfer_Fluid": "S = int32 LE disabled lane count + lane indices.",
    "Layout_TrainTransfer_Fluid_Flipped": "S = int32 LE disabled lane count + lane indices.",
}

# Islands added after 1122 gameFiles: train station spacers (1.1). No entries in
# the 1122 catalog; assume 1x1 with no build area (same as other rail nodes).
PATCHED_ISLANDS = [
    "Layout_TrainSpacerStraightShape",
    "Layout_TrainSpacerStraightFluid",
    "Layout_TrainSpacerBentShape",
    "Layout_TrainSpacerBentFluid",
]


def load_translations() -> dict[str, str]:
    d = json.loads(TRANS_PATH.read_text(encoding="utf-8"))
    entries = d.get("Entries", {})
    import re

    copy_re = re.compile(r"<copy-from:([^>]+?)\s*/>")

    def resolve(value: str, depth: int = 0) -> str:
        if depth > 12 or not isinstance(value, str):
            return value

        def repl(m):
            target = m.group(1).strip()
            return resolve(entries.get(target, target), depth + 1)

        return copy_re.sub(repl, value)

    clean_re = re.compile(r"<[^>]+>")
    out = {}
    for k, v in entries.items():
        if not isinstance(v, str):
            continue
        v = resolve(v)
        v = v.replace("<br>", " ").replace("<br/>", " ")
        v = clean_re.sub("", v)
        out[k] = v
    return out


def build_buildings(trans: dict[str, str]) -> dict:
    vortex_raw = json.loads(VORTEX_BUILDINGS.read_text(encoding="utf-8"))
    vortex_ports = {}
    for variant in vortex_raw:
        for iv in variant["InternalVariants"]:
            vortex_ports[iv["Id"]] = {
                "beltInputs": [
                    {"pos": [i["Position_L"].get("X", 0), i["Position_L"].get("Y", 0), i["Position_L"].get("Z", 0)],
                     "dir": i.get("Direction_L", 0)}
                    for i in iv.get("BeltInputs", [])
                ],
                "beltOutputs": [
                    {"pos": [i["Position_L"].get("X", 0), i["Position_L"].get("Y", 0), i["Position_L"].get("Z", 0)],
                     "dir": i.get("Direction_L", 0)}
                    for i in iv.get("BeltOutputs", [])
                ],
                "mirroredId": iv.get("MirroredInternalVariantId"),
            }

    raw = json.loads(
        (ROOT / ".venv/Lib/site-packages/shapez2/gameFiles/buildings.json").read_text(encoding="utf-8")
    )
    variants_raw = {b["Id"]: b for b in raw["Buildings"]}
    all_variant_ids = set(variants_raw) | set(PATCHED_BUILDINGS)
    known_trans_variants = {
        k[len("building-variant."):-len(".title")]
        for k in trans
        if k.startswith("building-variant.") and k.endswith(".title")
    }

    variants: dict[str, dict] = {}
    internal: dict[str, dict] = {}

    def add_variant(vid: str):
        title = trans.get(f"building-variant.{vid}.title", vid)
        desc = trans.get(f"building-variant.{vid}.description", "")
        cat = VARIANT_CATEGORY.get(vid, "other")
        entry = {
            "title": title,
            "description": desc,
            "category": cat,
            "internalVariants": [],
        }
        if vid in PATCHED_BUILDINGS:
            entry["note"] = PATCHED_BUILDINGS[vid]["note"]
            entry["patched"] = True
        variants[vid] = entry

    for vid in sorted(all_variant_ids):
        if vid not in known_trans_variants and vid != "HubDefaultVariant":
            continue
        if vid == "HubDefaultVariant":
            continue  # non-buildable internal Hub; skip
        add_variant(vid)
        v = variants[vid]
        if vid in variants_raw:
            for iv in variants_raw[vid]["InternalVariants"]:
                tiles = [[t.get("X", 0), t.get("Y", 0), t.get("Z", 0)] for t in iv["Tiles"]]
                v["internalVariants"].append(iv["Id"])
                internal[iv["Id"]] = {
                    "variant": vid,
                    "title": v["title"],
                    "tiles": tiles,
                    "size": [
                        max(t[0] for t in tiles) - min(t[0] for t in tiles) + 1,
                        max(t[1] for t in tiles) - min(t[1] for t in tiles) + 1,
                        max(t[2] for t in tiles) - min(t[2] for t in tiles) + 1,
                    ],
                    "ports": vortex_ports.get(iv["Id"]),
                    "note": NOTES.get(iv["Id"], ""),
                }
        elif vid in PATCHED_BUILDINGS:
            entry = PATCHED_BUILDINGS[vid]
            for iid, tiles in entry["internal"].items():
                v["internalVariants"].append(iid)
                internal[iid] = {
                    "variant": vid,
                    "title": v["title"],
                    "tiles": tiles,
                    "size": [
                        max(t[0] for t in tiles) - min(t[0] for t in tiles) + 1,
                        max(t[1] for t in tiles) - min(t[1] for t in tiles) + 1,
                        max(t[2] for t in tiles) - min(t[2] for t in tiles) + 1,
                    ],
                    "ports": None,
                    "note": NOTES.get(iid, entry["note"]),
                    "patched": True,
                }

    # Drop empty categories / normalize tooltip.
    return {
        "meta": {
            "gameVersion": "1.1.0-rc2 (blueprint V=1137, major 4)",
            "source": "shapez2 2.1.1 gameFiles (V1122) + 1.1 translations + V1137 corpus inference for new displays/CCW rotator",
            "rotation": "R is clockwise 0..3; Forward R=0 -> +X (East), 1 -> +Y (South), 2 -> -X (West), 3 -> -Y (North)",
            "layer": "L is the vertical layer offset (0, 1, 2, ...); tile Z offsets inside multi-tile buildings add to L",
            "omittedDefaults": "X=0, Y=0, L=0, R=0, absent C",
        },
        "variants": variants,
        "internalVariants": internal,
    }


def build_islands(trans: dict[str, str]) -> dict:
    out = {}
    for iid, isl in sorted(islands.allIslands.items()):
        title = trans.get(f"island-layout.{iid}.title")
        if not title:
            try:
                title = isl.title.translate().renderToStringNoFeatures()
            except Exception:
                title = iid
        desc = trans.get(f"island-layout.{iid}.description", "")
        areas = [[r.topLeft.x, r.topLeft.y, r.size.width, r.size.height] for r in isl.totalBuildArea]
        out[iid] = {
            "title": title.replace("\n", " "),
            "description": desc,
            "group": isl.group.id,
            "tiles": [[t.pos.x, t.pos.y, t.pos.z] for t in isl.tiles],
            "unitCost": isl.islandUnitCost,
            "buildAreas": areas,
            "hasBuildArea": bool(areas),
            "note": ISLAND_NOTES.get(iid, ""),
        }
    for iid in PATCHED_ISLANDS:
        title = trans.get(f"island-layout.{iid}.title", iid)
        desc = trans.get(f"island-layout.{iid}.description", "")
        out[iid] = {
            "title": title,
            "description": desc,
            "group": "TrainStationGroup",
            "tiles": [[0, 0, 0]],
            "unitCost": 1,
            "buildAreas": [],
            "hasBuildArea": False,
            "note": "Train station spacer (new in 1.1); 1x1 footprint inferred (not in the 1122 catalog).",
            "patched": True,
        }
    return {
        "meta": {
            "islandSize": 20,
            "coordinateSystem": "X east, Y south, Z up/layer; rotation R clockwise 0..3",
            "buildAreas": "Each rect is [x, y, width, height] in the island's own unrotated tile grid (20 tiles per chunk). For island rotation R, the build area is rotated CW by R around (9.5, 9.5). Nested building coordinates are stored in that rotated frame.",
            "source": "shapez2 2.1.1 gameFiles/islands.json + 1.1 translations + inferred 1.1 spacers",
        },
        "islands": out,
    }


def write_markdown(bdata: dict, idata: dict) -> None:
    lines = [
        "# Buildings reference",
        "",
        "Source: " + bdata["meta"]["source"] + ".",
        "",
        "Conventions: `R` rotates clockwise: **0 = East (+X), 1 = South (+Y), 2 = West (-X), 3 = North (-Y)**.",
        "`L` is the layer (0 = ground, 1/2 = lifted layers); multi-tile buildings list `(x,y,z)` tile offsets",
        "rotated around the building origin by `R`.",
        "Ports (`in`/`out`) are `(x,y,z) dir` offsets rotated by `R`.",
        "Full machine-readable data: `references/data/buildings.json`.",
        "",
    ]
    by_cat: dict[str, list[str]] = {}
    for vid, v in bdata["variants"].items():
        by_cat.setdefault(v["category"], []).append(vid)

    cat_titles = {
        "belts": "Belts & logistics",
        "pipes": "Pipes & fluids",
        "wires": "Wires, signals, labels & displays",
        "processing": "Shape / fluid processing",
        "extraction": "Extraction",
        "simulated": "Simulated machines (creative / blueprint-only products)",
        "creative": "Creative / sandbox producers",
        "other": "Other",
    }
    for cat in ["belts", "pipes", "wires", "processing", "extraction", "simulated", "creative", "other"]:
        vids = sorted(by_cat.get(cat, []))
        if not vids:
            continue
        lines += [f"## {cat_titles[cat]}", ""]
        for vid in vids:
            v = bdata["variants"][vid]
            lines.append(f"### {v['title']} — `{vid}`")
            if v.get("description"):
                lines.append(v["description"])
            if v.get("note"):
                lines.append(f"_{v['note']}_")
            lines.append("")
            lines.append("| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |")
            lines.append("| --- | --- | --- | --- | --- |")
            for iid in v["internalVariants"]:
                iv = bdata["internalVariants"][iid]
                tiles = " ".join(f"({t[0]},{t[1]},{t[2]})" for t in iv["tiles"])
                if len(iv["tiles"]) > 9:
                    tiles = f"{len(iv['tiles'])} tiles: " + tiles[:120] + "…"
                ports = ""
                if iv.get("ports"):
                    ins = ", ".join(f"in({p['pos'][0]},{p['pos'][1]},{p['pos'][2]})→{p['dir']}" for p in iv["ports"]["beltInputs"])
                    outs = ", ".join(f"out({p['pos'][0]},{p['pos'][1]},{p['pos'][2]})→{p['dir']}" for p in iv["ports"]["beltOutputs"])
                    ports = " ".join(x for x in (ins, outs) if x)
                note = iv.get("note", "").replace("\n", " ")
                if len(note) > 160:
                    note = note[:157] + "…"
                lines.append(
                    f"| `{iid}` | {iv['size'][0]}×{iv['size'][1]}×{iv['size'][2]} | {tiles} | {ports} | {note} |"
                )
            lines.append("")
    (REF / "buildings.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    ilines = [
        "# Islands reference",
        "",
        "Source: " + idata["meta"]["source"] + ".",
        "",
        idata["meta"]["buildAreas"],
        "",
        "`buildAreas` rects are `[x, y, width, height]`; `tiles` are the island chunk offsets.",
        "Islands with `hasBuildArea=false` hold no nested building blueprint (`B`).",
        "Machine-readable data: `references/data/islands.json`.",
        "",
        "## Island list",
        "",
        "| Island ID | Title | Tiles | Unit cost | Build area | Notes |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for iid, isl in idata["islands"].items():
        tiles = " ".join(f"({t[0]},{t[1]},{t[2]})" for t in isl["tiles"])
        area = "yes" if isl["hasBuildArea"] else "no"
        note = isl.get("note", "").replace("\n", " ")
        if len(note) > 110:
            note = note[:107] + "…"
        ilines.append(
            f"| `{iid}` | {isl['title']} | {tiles} | {isl['unitCost']} | {area} | {note} |"
        )
    (REF / "islands.md").write_text("\n".join(ilines) + "\n", encoding="utf-8")


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    trans = load_translations()
    bdata = build_buildings(trans)
    idata = build_islands(trans)
    (DATA / "buildings.json").write_text(
        json.dumps(bdata, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    (DATA / "islands.json").write_text(
        json.dumps(idata, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    write_markdown(bdata, idata)
    print(
        f"variants {len(bdata['variants'])}, internal {len(bdata['internalVariants'])}, "
        f"islands {len(idata['islands'])}"
    )
    uncat = [vid for vid, v in bdata["variants"].items() if v["category"] == "other"]
    print("other category:", uncat)


if __name__ == "__main__":
    main()
