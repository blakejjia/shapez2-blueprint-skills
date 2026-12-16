# Agent-Friendly Blueprint Inspection & Feasibility Formulas

## Why raw blueprint JSON is unfriendly

A Shapez 2 blueprint is an encoded envelope around a deeply nested JSON with 3D tile offsets, rotations, layer numbers, compact keys (T/X/Y/L/R/C), and no semantic grouping. For an LLM/agent:
- raw JSON is verbose, spatially opaque, and easy to mis-edit;
- port directions and layer gaps are hard to see;
- feasibility mistakes happen after dozens of entries are already written.

Recommended approach: keep the game format as the **interchange/storage format**, and add a **human/agent-friendly authoring + inspection layer**.

## Pipeline suggestion

1. **Author** in a compact declarative form:
   - Recipe JSON (existing: lines, belt_path, repeat, labels/signals configs) — already much friendlier than raw entries.
   - For complex routing (stackers, full-speed 12-lane tiles), let the generator script compute/solve routing from constraints (example: scripts/build_3layer_templates.py uses max-flow vertex-disjoint routing for 1层/2层堆叠), then write .spz2bp.
   - Avoid hand-writing raw blueprint JSON.
2. **Inspect before shipping** with scripts/bp_agent.py:
   - Markdown report with ports, layers, machine counts, speed checks, connectivity;
   - ASCII maps per layer for spatial debugging.
3. **Validate/install** with scripts/shapez2_bp.py build/validate and cover Icon.Data.

## New inspection tool: scripts/bp_agent.py

### Check a blueprint
    python scripts/bp_agent.py check <file.spz2bp | SHAPEZ2-code> [--maps] [--json]

Outputs:
- platform id, rotation, chunks, build cells/layer, notch ports per side per layer;
- belt/fluid port totals and port groups by layer/side/direction with sample coordinates;
- per-layer entry counts and important machine counts;
- full-speed ratio check for detected machines (expected vs actual);
- structural validation errors/warnings and belt-port connectivity issues (0 = all inputs fed / outputs consumed; Trash inputs are optional);
- optional ASCII maps per layer (legend in the report), e.g. I=input port O=output port K=stacker R=rotator C=cutter P=painter N=pin pusher W=swapper X=mixer T=trash Y=splitter M=merger lift ^/v > v < ^ belt arrows / \\ curves p pipe f/F fluid ports.

### Estimate feasibility before designing
    python scripts/bp_agent.py estimate --platform Foundation_2x4 --in-groups 2 --out-groups 2 --layers 2 --machine StackerStraight

Reports:
- platform chunk count, build-area cells/layer, notch ports per side/layer;
- whether requested input/output lanes fit on one side across available layers;
- required full-speed machine count from the speed ratios;
- machine footprint and height, total buildable cells across the requested layers, and an area-only lower bound. Lane counts are totals across layers.

## Formulas for feasibility / estimation

### Terminology / units (fixed)
- 1 lane = one single belt lane = 180 items/min at reference (upgrades are percentage multipliers; ratios never change).
- 1 group = 一条传送带 = 4 lanes = 720 items/min; fluid lane = 1800 L/min, fluid group = 4 lanes = 7200 L/min.
- 1层 = one full 4-belt group on one building layer; 3层 = 3 groups = 12 belts per direction.

### Platform / port capacity
- Platform footprint: w × h chunks, each chunk 20×20 tiles; buildable area A_layer = number of distinct cells in islands.json buildAreas (after rotation).
- Notch capacity per side per layer (Foundation w×h chunks):
  - E and W sides: P_E = P_W = 4 × h
  - N and S sides: P_N = P_S = 4 × w
  Example: Foundation_1x1 (w=1,h=1): 4 each; Foundation_1x2 (w=2,h=1): E/W=4, N/S=8; Foundation_2x4 (w=4,h=2): E/W=8, N/S=16.
- Port fit check (one side in, one side out):
  lanes_in <= P_in_side × layers_available_on_side
  lanes_out <= P_out_side × layers_available_on_side
  If false, the platform cannot host that interface — choose a larger platform (ask the user first when 1x1 fails).

### Full-speed machine count
- Reference rate R = 180 items/min per lane, 1800 L/min per fluid lane.
- For a machine with max throughput m (items/min per lane): required_count = ceil(input_lanes × R / m).
- Equivalent ratios at reference:
  - 1:1 machines: n = input_lanes × ratio (ratio = 180 / m)
  - Rotator/Reverse/180°: ratio 2
  - Half Destroyer / Pin Pusher: ratio 3
  - Cutter / Painter / Mini-Miner: ratio 4
  - Straight Stacker (2:1): n = output_lanes × 6 (consumes 2 × output_lanes input lanes)
  - Bent Stacker (2:1): n = output_lanes × 4
  - Crystal Generator: ratio 6; Swapper: 4 per 2-lane pair = 2 × output_lanes
  - Color Mixer: 2 mixers per full output fluid lane (each consumes 450 L/min per input color, outputs 900 L/min)
  - Painter consumes 4 × 450 = 1800 L/min per full shape lane (1 fluid lane)
  - Crystal Generator consumes 6 × 600 = 3600 L/min per full shape lane (2 fluid lanes)
- Output ratio check: Cutter 1:2 → output_lanes = 2 × input_lanes; Stacker 2:1 → input_lanes = 2 × output_lanes.
- Machine-readable values: references/data/speeds.json; human table: references/speeds.md.

### Vertical / layer feasibility
- Building height h_z = max(tile z) − min(tile z) + 1 from catalog tiles.
- Allowed origin layers for a building on an L-layer platform: L in [0, L−h_z]; e.g. Stacker h_z=2 on 3-layer platform can start at L0 or L1 only; two stackers cannot overlap the same xy,z tiles.
- Layer total cells: A_layer × usable_layers_set; sum of machine tile areas per layer must be <= A_layer minus routing reserve.

### Area lower bound
- Machine tile area S = required_count × tiles_per_machine (catalog tiles count).
- Raw utilization u = S / (A_layer × effective_layers).
- `fit_estimate` is `INSUFFICIENT_AREA` when machines alone exceed the total area, otherwise `UNKNOWN`. No routing or packing is implied. `fits_ports_per_side` compares each direction independently against the largest side and excludes fluid ports.
- The check report counts each speed family once. Inspect `speed_checks[].variants` for counts by internal ID. Mixed variants have a null `internal_id`. Verify actual transformations and flows separately.

### Sufficient / constructive checks (what our tools actually prove)
- shapez2_bp.validate_blueprint: structural validity — known IDs, overlaps, rotated build areas, layer range, V1122 compatibility.
- bp_agent.py belt-port connectivity: every required belt input has a facing output neighbor and every output has a consumer (Trash optional inputs ignored).
- For complex routing: max-flow vertex-disjoint routing on the layer grids (used by template generators) proves a non-overlapping belt path set exists; after placement, re-run validate + connectivity check.
- Verification levels: CONNECTIVITY_CHECKED (tooling verified) vs GAME_VERIFIED (tested in game).

## Concrete examples

- 3层顺转 (1x1): IN 12 lanes / OUT 12 lanes; rotators 24; expected 12×2=24 -> OK; ports: L0/L1/L2 W 4 IN each, E 4 OUT each.
- 1层堆叠 (1x2): IN 4 lanes L0 + IN 4 lanes L1 = 8; OUT 4 lanes L0; stackers 24; expected OUT 4×6=24 -> OK.
- 2层堆叠 (2x4): IN 8 lanes L0 W + IN 8 lanes L1 E = 16; OUT 8 lanes L0 N; stackers 48; expected OUT 8×6=48 -> OK.

## Suggestions for future improvements

1. **Authoring DSL**: add a tiny YAML-like text recipe (platform + named ports + machine groups + repeat/array) that compiles to Recipe JSON; keep Recipe JSON as machine source of truth.
2. **Auto-router**: keep using max-flow/A* for lane routing (as in stacker generators), exposed as a reusable planner module with obstacles per layer.
3. **Strict full-speed mode**: make generator reject layouts unless required_count matches actual machine counts from speeds.json.
4. **Preview image**: generate an SVG/PNG contact sheet per design (layer-separated + port labels) for human/agent review; ASCII maps in bp_agent.py are the text fallback.
5. **Port contract notation**: document each blueprint in a fixed header: platform, layer, input groups (side/layer/lanes), output groups, machine counts, expected ratios, verification level.
6. **Never hand-edit raw JSON** for final files; edit recipes/generators, then regenerate and run check + validate.
