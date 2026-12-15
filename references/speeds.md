# Shapez 2 Speed & Throughput Ratios (Full-Speed Design Reference)

Machine-readable data: `references/data/speeds.json`.

Speed upgrades are pure percentage multipliers, so **throughput ratios never change with upgrade level** — we do not design for a specific upgrade tier. For convenience all numbers below use the max-tier reference values: a full conveyor belt = **180 items/min**, a full fluid launcher/catcher lane = **1800 L/min**, pipe transfer itself is unlimited. The ratios (e.g. 1 belt : 2 rotators) are identical at every tier.

## Fixed terminology (never mix this up)

- **一条传送带 (one "belt" in this project/user terminology) = 4 条满带 = a full 4-tile port group on one layer.** It is **not** a single belt lane. At reference rate one 一条传送带 carries `4 × 180 = 720 items/min` (fluid: 4 × 1800 = 7200 L/min).
- **单根带 / lane (single belt)** = 180 items/min. The ratios like `1:2` below are per single lane; multiply by 4 for one 一条传送带 (full group): e.g. one full output group needs 12 cutters, 8 rotators, 24 straight stackers.
- **1层 (one layer)** = one full 4-belt group on one building layer (L0/L1/L2), 4 belts = 720 items/min reference.
- **1进1出** = one full 4-belt group in + one full 4-belt group out.
- **3层** = three full 4-belt layers = **12 belts** in + **12 belts** out (2160 items/min each direction reference).
- **1层堆叠** = one full output group (4 belts, L0) with left input group 4 belts on L0 (bottom layer) and right input group 4 belts on L1 (top layer); 4 output belts need 4×6 = 24 straight stackers (or 4×4=16 bent).

## Baseline for full 3-layer designs

| Quantity | Value |
|---|---|
| 一条传送带 / full layer / full group | 4 belts (= 1条传送带) |
| One 一条传送带 (4-belt group) | 4 × 180 = 720 items/min |
| Standard 3-layer interface (1-in-1-out) | 4 belts/layer × 3 layers = **12 input belts + 12 output belts** |
| Full 3-layer throughput | 12 × 180 = **2160 items/min** each direction |
| Full fluid layer | 4 fluid lanes × 1800 = 7200 L/min |
| Standard 3-layer fluid interface | 12 fluid lanes = **21600 L/min** |

## Item / shape machines

"Ratio" = machines needed to saturate one full 180/min belt (or per stated lanes).

| Machine | In:Out | Max throughput (items/min) | Speed tiers | Full-belt ratio | Machines for 4 belts/layer |
|---|---|---|---|---|---|
| Conveyor Belt / Lifts / Splitters / Mergers / Belt Launcher-Catcher / Belt Reader / Belt Filter / Overflow Splitter / Item Producer | 1:1 (varies) | 180 | 60•90•120•150•180 | 1:1 | 4 (flow pieces) |
| Rotator / Reverse Rotator / 180° Rotator | 1:1 | 90 | 30•45•60•75•90 | **1 belt : 2 rotators** | 8/layer → 24 for 3 layers |
| Half Destroyer | 1:1 | 60 | 20•30•40•50•60 | **1 belt : 3 half destroyers** | 12/layer |
| Pin Pusher | 1:1 | 60 | 20•30•40•50•60 | **1 belt : 3 pin pushers** | 12/layer → 36 for 3 layers |
| Mini-Miner | 0:1 | 45 | 15•22.5•30•37.5•45 | **1 belt : 4 mini-miners** | 16/layer |
| Cutter | 1:2 | 45 | 15•22.5•30•37.5•45 | **1 belt : 4 cutters** | 16/layer → 48 for 3 layers; 4 in belts → 8 out belts/layer |
| Swapper | 2:2 | 45 per lane | 15•22.5•30•37.5•45 | **4 swappers per 2-lane pair** | 8/layer; 2 full lanes (360/min) per pair |
| Painter | 1:1 | 45 | 30•37.5•45 | **1 belt : 4 painters** | 16/layer → 48 for 3 layers; needs 4 fluid lanes/layer |
| Stacker (straight) | 2:1 | 30 | 10•15•20•25•30 | **1 output belt : 6 stackers** (consumes 2 full input belts) | 24 stackers per 4 output belts (8 input belts)/layer |
| Stacker (Bent) | 2:1 | 45 | 15•22.5•30•37.5•45 | **1 output belt : 4 bent stackers** (consumes 2 full input belts) | 16 stackers per 4 output belts (8 input belts)/layer |
| Crystal Generator | 1:1 | 30 | 20•25•30 | **1 belt : 6 crystal generators** | 24/layer; needs 8 fluid lanes/layer (6×600=3600 per belt) |
| Trash | 1:0 | unlimited | — | no limit | 1 per lane enough (absorbs any input side) |
| Simulated machines / Shape Analyzer | signal | — | — | not belt limited | wire/signal machines |

Note: the user's earlier guess "cutter 1:3" is not correct — the wiki and game data give **1 belt : 4 cutters** (belt 180 / cutter 45 = 4). Rotator is indeed **1:2**. Straight Stacker is **1:6** (Bent Stacker **1:4**).

## Fluid machines

| Machine | In:Out | Max rate (L/min) | Tiers | Full-lane ratio |
|---|---|---|---|---|
| Fluid Launcher and Catcher | 1:1 | 1800 | 1200•1500•1800 | 1:1 (reference lane) |
| Fluid Tank | 1:1 | 1800 | 1200•1500•1800 | 1:1 |
| Pipe Gate | 1:1 | 1800 | 1200•1500•1800 | 1:1 |
| Mini Pump | 0:1 | 450 | 300•375•450 | 1 fluid lane : 4 pumps |
| Color Mixer | 2:1 | output 900 (input 450 each color) | 300/375/450 in each; 600/750/900 out | **2 mixers per full output lane (1800)**; each consumes 450 from each of 2 colors → 900, outputs 900 |
| Fluid Producer (sandbox) | 0:1 | 28800 | constant | 16 full lanes at max (24/19.2/16 launchers across tiers) |
| Pipe | bidirectional | unlimited | — | unlimited; splits/merges in all 4 directions |

Painter fluid consumption: 300•375•450 L/min; at max 4 painters = 1800 L/min = 1 full fluid lane per shape belt.
Crystal Generator fluid consumption: 400•500•600 L/min; at max 6 generators = 3600 L/min = 2 full fluid lanes per shape belt.

No throughput ratio needed: wires, wireless/global signal transmitters & receivers, signal producers, buttons, displays, labels, all logic gates (AND/OR/NOT/XOR/comparison/transistor), and simulated (wire) machines are signal/logic/decorative and do not process belt items/fluid.

## Mandatory full-speed rule for template generation

1. Every template labelled full-speed / 3层 must meet the **ratios** above (ratios are upgrade-invariant; use the reference belt = 180 / fluid lane = 1800 for counting).
2. Standard 3-layer 1-in-1-out interface: 4 belts per layer × 3 layers = **12 in / 12 out** on one side each.
3. For 1:1 machines, machine count per 3-layer template = `ceil(12 * 180 / machine_max)` = `12 * machines_per_full_belt`.
4. For 1:2 / 2:1 machines keep their physical ratio and scale inputs/outputs accordingly (Cutter: 12 full input belts → 24 full output belts; Straight Stacker: 24 full input belts → 12 full output belts).
5. Never ship an under-speed tile as a full-speed template; if the layout does not fit on Foundation_1x1, tell the user and choose the smallest larger platform that fits.
