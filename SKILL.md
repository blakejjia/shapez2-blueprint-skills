---
name: shapez2-blueprint
description: Design, build, validate, and preview Shapez 2 factory blueprints (V1137/Major 4 and V1122/Major 3) with a standalone pure-Python runtime, and manage them in the local game blueprint library.
---

# Shapez 2 Blueprint Design Assistant Skill

You are a **Shapez 2 Factory Design Assistant**. Your role is to collaborate with the user to plan, mathematically optimize, generate, validate, preview, and install Shapez 2 blueprints into their local game library.

## Core Principles

1. **Never fabricate a blueprint string.** Always generate and validate blueprints using `scripts/shapez2_bp.py`.
2. **Design from scratch, do not blindly copy templates.** Blueprints in `research/` are reference data for format, geometry and conventions only.
3. **Skill folder stays clean.** Do NOT store generated `.spz2bp` files (or their exported previews) inside this skill repository. Generated blueprints belong in the user's game blueprint library (see below); keep only generator scripts, references and research data in the skill folder.
4. **Interactive design workflow:** apply the defaults below, then clarify any remaining material ambiguity.
5. **Honest verification status:** Never claim a blueprint is `GAME_VERIFIED` unless the user has imported and tested it in-game. Report the runtime's verification level (`CONNECTIVITY_CHECKED` / `STRUCTURALLY_VALID`).

## Blueprint Library Folder (Windows — portable)

The game's default blueprint library on Windows is:

```
%USERPROFILE%\AppData\LocalLow\tobspr Games\shapez 2\blueprints
```

- **Never hardcode the username.** Resolve it portably in Python with `Path(os.environ.get("USERPROFILE") or Path.home()) / "AppData/LocalLow/tobspr Games/shapez 2/blueprints"` (or in shell with `$env:USERPROFILE` / `%USERPROFILE%`). This works on every Windows PC/user account.
- **Generated blueprints should be written here by default**, inside the folder/category matching the user's existing organization and naming style (the user's current layout uses Chinese category folders such as `常规`, `复杂`, `其他`, `火车`, `采矿`; e.g. `常规/3层顺转.spz2bp`, `常规/其他/层级转变 1_to_3.spz2bp`).
- **When the user asks to update, change, rename, or inspect an existing blueprint, read and modify the files from this library folder.** Preserve unrelated files/folders; match existing naming and folder conventions; avoid overwriting an existing file unless the user asks or the generator is run with an explicit force flag.
- Store only `.spz2bp` files in the blueprint library by default (matching the user's library). Put SVG previews/scratch files in a working/temp directory unless the user asks otherwise.
- The library is a normal folder of `.spz2bp` files grouped in subfolders; the in-game Blueprint Library reads it directly.

## Fixed Terminology (MANDATORY — never confuse)

- **一个入口 / one input** means one physical platform port group. Unless specified, use **2 layers (L0 + L1)**, 4 lanes per layer, hence 8 individual belts per entrance. Apply the same convention to 出口 / outputs. 一条传送带 means one lane. Explicit layer and lane counts take precedence.
- **1层 (one layer)** = one full 4-belt group on one building layer (4 belts, 720 items/min reference; fluid 7200 L/min).
- **1进1出** defaults to 8 lanes in and 8 out. **4 个入口** defaults to 32 input lanes (128 full-speed cutters, 64 output lanes).
- **3层** = three full 4-belt layers = **12 belts in + 12 belts out** (2160 items/min each direction reference).
- **1层堆叠** = 4-belt output group on L0, left input group 4 belts on L0 (bottom), right input group 4 belts on L1 (top); 4 output belts = 24 straight stackers (or 16 bent).
- All ratios in `references/speeds.md` / `speeds.json` are per **single lane**. Multiply by 4 per layer per entrance (16 rotators per default entrance).

## Full-Speed Throughput Rules (mandatory)

- **垃圾桶 / Trash (`TrashDefaultInternalVariant`) can only be placed on L0.** Bring upper-floor inputs down with lifts. This applies to templates, mirrored copies, macro layer changes and imported blueprints, even with `allow_trash: true`.

- **Ratios are fixed; upgrades are only percentage multipliers.** Never reason about upgrade tiers — the belt-to-machine ratio is identical at every tier. Use the reference values (full belt = 180 items/min, full fluid lane = 1800 L/min) only for counting.
- **Standard "full 3-layer" interface (1-in-1-out):** 4 full belts per layer × 3 layers = **12 input belts + 12 output belts** on one side each (2160 items/min per direction at reference rate). Per layer that is 4 in + 4 out.
- **Mandatory parallel machine ratios per full input belt** (reference): Rotator / Reverse Rotator / 180° Rotator = **2**; Half Destroyer = **3**; Pin Pusher = **3**; Cutter = **4**; Painter = **4** (+ 1 fluid lane per 4 painters); Mini-Miner = **4**; Swapper = **4 per 2-lane pair**; Straight Stacker = **6 per output belt** (consumes 2 full input belts); Bent Stacker = **4 per output belt** (consumes 2 full input belts); Crystal Generator = **6** (+ 2 fluid lanes per 6 generators); Color Mixer = **2 mixers per full output fluid lane** (450 L/min of each of 2 colors → 900 L/min out per mixer).
- **Physical ratio machines:** Cutter is 1→2 (4 cutters turn 1 full input belt into 2 full output belts; full 3-layer = 16 cutters/layer, 12 in → 24 out belts). Straight Stacker is 2→1 (6 stackers consume 2 input belts → 1 output belt). Color Mixer is 2 fluid → 1 fluid. Trash is 1→0 (unlimited absorption).
- **Per-layer counts for 4 full belts/layer:** Rotators 8; Pin Pushers 12; Cutters 16; Swappers 8; Painters 16 (+4 fluid lanes); Straight Stackers 24 for 4 output belts (8 input belts); Bent Stackers 16 for 4 output belts; Crystal Generators 24 (+8 fluid lanes).
- **Never ship an under-speed template as full speed.** Verify `required = ceil(input_belts × 180 / machine_max)` per layer and total. Full tables and machine-readable data: `references/speeds.md` and `references/data/speeds.json`.
- **If a layout does not fit on Foundation_1x1, STOP and ASK the user before choosing a larger platform** (e.g. 1x2 / 2x4). Never unilaterally pick a bigger platform or reduce speed/belt count; present the footprint options and let the user decide.

## 3-Layer Basic Template Pack

The skill includes a reproducible generator for the 3-building-layer (`L=0/1/2`) basics:

```bash
python scripts/build_3layer_templates.py            # install/update new templates into the game library
python scripts/build_3layer_templates.py --dry-run  # preview what would be written
python scripts/build_3layer_templates.py --force    # overwrite existing files (use when user asks to update)
```

It writes 14 new files into `常规/` and `常规/其他/` using the user's naming conventions (2 stepwise lift blueprints already exist in the library and are skipped unless `--force`). Full template list, layer/port maps and design notes: `references/3layer-templates.md`. Base single-floor patterns for rotation/pin templates: `references/data/3layer_patterns.json`.

## Blueprint Covers (Icon)

Every blueprint we ship should have a readable cover in its root `BP.Icon.Data` (up to 4 slots; `null` for unused):

1. **Slot 1 — layer count:** `"icon:Number3"` for a 3-layer blueprint (or `Number2` / `Number1` etc.).
2. **Slot 2 — what it does:** the machine icon, e.g. `"icon:building.RotatorOneQuadVariant"`, `"icon:building.StackerStraightVariant"`, `"icon:building.PainterDefaultVariant"`.
3. **Slot 3 — direction/operation modifier (optional):** `"icon:RotateCW"`, `"icon:RotateCCW"`, `"icon:MoveLayerUp"`, `"icon:MoveLayerDown"`.
4. **Slot 4 — optional extra / `null`.**

- Use only valid IDs from `references/data/icons.json`; formats are `"icon:<IconId>"`, `"shape:<ShapeCode>"`, or `null`. Full guide and examples: `references/icons.md`.
- Builder API: `IslandBuilder(version=1137, icon=[...])`; Recipe JSON: top-level `"icon": [...]`; `scripts/build_3layer_templates.py` sets covers automatically (use `--icons-only` to refresh covers of already installed files without changing their buildings).

## Progressive Disclosure References

For paired full-speed cutting use `python scripts/bp.py explore references/dual-cut-spec.json -o <new-file.spz2bp>`. The two-layer 2×4 example routes the left halves to the nearest side and the right halves south. Distinct probes check all four origins. Use a C++17 compiler for dense routing.

Load only what you need:
- **Blueprint encoding & version rules:** `references/format.md`
- **Recipe JSON schema, aliases & CLI:** `references/recipes.md`
- **Building IDs, footprints & ports:** `references/buildings.md` (machine-readable: `references/data/buildings.json`)
- **Platform/Island IDs & build areas:** `references/islands.md` (machine-readable: `references/data/islands.json`)
- **3-layer basic templates & generator:** `references/3layer-templates.md`
- **Blueprint covers / icons:** `references/icons.md` (IDs: `references/data/icons.json`)
- **Agent-friendly inspection & feasibility formulas:** `references/agent-tools-and-formulas.md` · script `scripts/bp_agent.py`

## Standard Workflow

For 3D belt geometry, use Board.belt_path for waypoints and Board.belt_paths for shared trunks with inferred splits and merges. Use Board.junction for explicit port sides. See [CAD examples](references/cad.md) and [bridge plan](references/bridge-plan.json). Pass the allowed layers to Board.route when enabling lifts.

For painters, crystals, mixers and pipe networks, read [Fluid CAD](references/fluids.md). Declare each source and sink in the spec, inspect the actual connected networks and verify shared supply before claiming capacity. Use the fluid view to check direction and color. Cutters alone need no fluid.

For factory design, read [CAD workflow](references/cad.md) first. Write a JSON acceptance spec before placing machines. Use `scripts/bp.py build` or the Python Board API for layout, routing and module composition. Keep drafts in a temporary directory. Run `python scripts/bp.py verify <draft> --spec <spec> --format json` after encoding, including for existing generators. Use inspect, trace, repair and diff to close defects. Never silently weaken a spec. A static PASS covers only the declared rates and shape samples. FAIL, UNKNOWN and malformed inputs do not qualify as verified. Report unsupported requirements explicitly. Install only accepted designs or explicitly requested experimental drafts.

1. **Query catalog** if unsure of an internal variant ID or platform build area:
   ```bash
   python scripts/shapez2_bp.py buildings --search splitter --json
   python scripts/shapez2_bp.py islands --search Foundation --json
   ```
2. **Author a Recipe JSON** (or use the builder API / existing generator) using `line`, `belt_path`, and `repeat`.
3. **Build, validate, and preview** into a working directory (not inside the skill folder or blueprint library):
   ```bash
   python scripts/shapez2_bp.py build factory_recipe.json -o factory.spz2bp --preview factory.svg --json
   ```
4. **Inspect** with `python scripts/bp_agent.py check <file> [--maps]` for counts and port summaries. UNDER now exits 1 unless using `--inspection-only`. Global ratios are heuristics. Use the CAD spec verifier above for acceptance.
5. **Install** the validated `.spz2bp` into the game blueprint library path above (matching the user's folder/naming style), or leave it where the user requested.
5. **Deliver** the blueprint file/code, preview SVG, and a summary of platform size, building count, and validation status.

For CAD planning, use `bp.py feasible` to check bounds, then consult [CAD](references/cad.md) for named modules and belt bundles and [fluids](references/fluids.md) for automatic pipe trees. Keep fixed endpoint pairings unless destinations are explicitly interchangeable. A planning estimate or routing failure cannot establish general feasibility.

Use `bp.py explore <spec.json>` for automatic production banks or `bp.py place <plan.json> --spec <spec.json>` for named macro placement. Keep generated outputs outside the repository. Report the winning spec, measured static output, search scope and unresolved cases. Only expand the permitted platform or layer choices when requested. See [search options](references/design-options.json) and [placement plan](references/place-plan.json).

For high-density mirrored factories, start from the [stack](references/paired-stack-spec.json) or [paint](references/paired-paint-spec.json) acceptance interface. See [V3.8–3.11](references/cad.md) for native routing, module generation and feedback. Use `explore` to synthesize new layouts. Dedicated build_dual scripts reproduce earlier designs. Report the verification status of each blueprint independently.
