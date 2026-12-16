# 3-Layer Basic Template Pack

This reference documents the basic Shapez 2 templates that use the platform's
three vertical building layers (`L=0`, `L=1`, `L=2`), how they are built, and
where they live in the user's game blueprint library.

## Covers (Icon)

Every installed template carries a readable cover in root BP.Icon.Data following references/icons.md: slot 1 = icon:Number3 (three layers), slot 2 = the machine/function icon, slot 3 = optional direction modifier (RotateCW, RotateCCW, MoveLayerUp, MoveLayerDown). Update existing covers without touching buildings via python scripts/build_3layer_templates.py --icons-only.

## Where files live

- **Generator:** `scripts/build_3layer_templates.py`
- **Base single-floor patterns:** `references/data/3layer_patterns.json`
- **Installed blueprints (game library):**
  `%USERPROFILE%\AppData\LocalLow\tobspr Games\shapez 2\blueprints`
  - `常规/` — processing / logistics tiles
  - `常规/其他/` — layer transitions
- The skill repository contains **no generated `.spz2bp` files**; running the
  generator installs them into the game library.

Portable path resolution (never hardcode a username):

```python
from pathlib import Path
import os
lib = Path(os.environ.get("USERPROFILE") or Path.home()) / "AppData/LocalLow/tobspr Games/shapez 2/blueprints"
```

> Full-speed status: every template must follow the mandatory throughput ratios in `references/speeds.md` / `references/data/speeds.json` (ratios are upgrade-invariant). The 3-layer pack is being upgraded to full-speed 4-belts/layer × 3 layers interfaces. Currently full-speed compliant: 01–03 (rotation), 08 (simple stacker prototype: 1 left + 1 right → 1 top), 11 (pin pusher), 14 (trash: 12 in, no output by design). Templates 04–07, 09–10, 12–13 still use reduced lane counts and are pending full-speed redesign.

## Installed templates

All blueprints are V1137 / major 4, platform `Foundation_1x1`, rotation R=0.
`L=0/1/2` are the three vertical building layers. West/east notch tiles are at
x=2 / x=17, y=8..11. Belt input = `BeltPortReceiver` (Belt Catcher); belt output =
`BeltPortSender` (Belt Launcher); fluid input = `FluidPortReceiver` (Fluid Catcher);
fluid output = `FluidPortSender` (Fluid Launcher).

| ID | Library path (relative to blueprints/) | Chinese / English | Layers & ports | Entries |
|---|---|---|---|---|
| 01 | `常规/3层顺转.spz2bp` | 顺转90度 (顺时针) / Rotate CW 90° | 3层相同; 每层4通道 西进东出 (共12进12出); 每层8个旋转器 | 240 |
| 02 | `常规/3层逆转.spz2bp` | 逆转90度 (逆时针) / Rotate CCW 90° | 3层相同; 每层4通道 西进东出; 每层8个反向旋转器 | 240 |
| 03 | `常规/3层转180.spz2bp` | 旋转180° / Rotate 180° | 3层相同; 每层4通道 西进东出; 每层8个180°旋转器 | 240 |
| 04 | `常规/其他/层级转变 1_to_3.spz2bp` | 升层 1层→3层 (L0→L2) / Lift2Up | 4通道 西(L0)进 → 东(L2)出 | 64 |
| 05 | `常规/其他/层级转变 3_to_1.spz2bp` | 降层 3层→1层 (L2→L0) / Lift2Down | 4通道 西(L2)进 → 东(L0)出 | 64 |
| 06a | `常规/其他/层级转变 1_to_2.spz2bp` | 升层 1层→2层 (L0→L1) / Lift1Up | 已存在原始蓝图(与本模板条目一致)，生成器默认跳过 | 64 |
| 06b | `常规/其他/层级转变 2_to_3.spz2bp` | 升层 2层→3层 (L1→L2) / Lift1Up | 4通道 西(L1)进 → 东(L2)出 | 64 |
| 07a | `常规/其他/层级转变 2_to_1.spz2bp` | 降层 2层→1层 (L1→L0) / Lift1Down | 已存在原始蓝图(结构等价)，生成器默认跳过 | 64 |
| 07b | `常规/其他/层级转变 3_to_2.spz2bp` | 降层 3层→2层 (L2→L1) / Lift1Down | 4通道 西(L2)进 → 东(L1)出 | 64 |
| 08 | `常规/1层堆叠.spz2bp` | 1层堆叠 / Stacker 1-layer full-speed | 1x2; 左输入1条=4条满带(L0底层) + 右输入1条=4条满带(L1顶层) → 顶部输出1条=4条满带(L0); 24个直堆叠器(1:6满速); 内部输出走L2升降; 封面 Number1 | 336 |
| 08b | `常规/2层堆叠.spz2bp` | 2层堆叠 / Stacker 2-layer full-speed | 2x4; 左输入2条=8条满带(L0底层) + 右输入2条=8条满带(L1顶层) → 顶部(长边北侧)输出2条=8条满带(L0, x8-11/28-31); 48个直堆叠器(1:6满速); 内部输出走L2升降; 封面 Number2 | 1146 |
| 09 | `常规/3层左右分开.spz2bp` | 切割 / Cutter 3层 | 3层相同; 每层2通道 西(y9,y11)进 → 东(y8-11) 4通道出; 每层2个切割器 | 138 |
| 10 | `常规/3层染色.spz2bp` | 染色 / Painter 3层 | 3层相同; 每层形状 西(y8)进→东(y8)出; 流体 西(y10)进; 每层1个染色器 | 75 |
| 11 | `常规/3层顶针.spz2bp` | 顶针 / Pin Pusher 3层 | 3层相同; 每层4通道 西进东出; 每层12个顶针(满带) | 288 |
| 12 | `常规/3层左右交换.spz2bp` | 左右交换 / Swapper 3层 | 3层相同; 每层4通道 西(y8-11)进 → 东(y8-11)出; 每层2对交换器 | 186 |
| 13 | `常规/3层混色.spz2bp` | 混色 / Color Mixer 3层 | 3层相同; 每层2流体 西(y8,y9)进 → 1流体 东(y9)出; 每层1个混色器 | 63 |
| 14 | `常规/3层垃圾桶.spz2bp` | 垃圾桶 / Trash 3层 | 每层4通道 西(y8-11)进 → L0 销毁(无输出) | 60 |

## Design notes

- **Rotation (01–03):** single-floor 4-lane full-throughput layout (each lane
  splits into two parallel rotators then merges) duplicated identically on
  L0/L1/L2.
- **Lifts (04–07):** 4 straight lanes through `Lift2Up`/`Lift2Down` (direct
  L0↔L2) or `Lift1Up`/`Lift1Down` (stepwise). Input ports are on the source
  layer at the west notch, output ports on the destination layer at the east notch.
- **Stacker (08):** `StackerStraight` occupies 2 vertical tiles, so stackers sit
  on L0 (A bank) and L1 (B bank) in separate rows; B-bank outputs descend to L0
  via `Lift1Down` so all 4 outputs exit on L0 east.
- **Cutter (09):** each cutter spans two rows; 2 cutters per floor at input y=9
  and y=11 produce 4 contiguous output lanes y=8..11.
- **Painter (10):** per floor one shape lane at y=8 and one fluid lane at y=10;
  `PipeJunction` R=3 at (10,10) feeds north into the painter's south tile (10,9).
- **Swapper (12):** two swappers per floor at (10,9) and (10,11), each spanning
  two rows; all 4 lanes pass straight through.
- **Color Mixer (13):** per floor two fluid inputs enter the mixer's west side
  at (8,8)/(8,9); output leaves east at (12,9) to the east notch.
- **Trash (14)** uses 12 ground-floor sinks at x=4,6,8. L1 and L2 descend through dedicated lifts.

## Regenerating / updating

```bash
python scripts/build_3layer_templates.py --dry-run
python scripts/build_3layer_templates.py              # writes missing files only
python scripts/build_3layer_templates.py --force      # overwrite existing files
python scripts/build_3layer_templates.py --preview-dir ./tmp_previews
```

Existing files are skipped by default (`06a` and `07a` correspond to the user's
existing `层级转变 1_to_2.spz2bp` and `2_to_1.spz2bp` and are intentionally not
overwritten unless `--force` is passed).

## Verification

Every generated blueprint passes the runtime validator (unknown IDs, overlaps,
rotated build area, layer range) with zero errors/warnings, and belt port
connectivity was checked separately (every belt/machine input has a facing
output neighbor). Status: `CONNECTIVITY_CHECKED`, not yet in-game verified.
